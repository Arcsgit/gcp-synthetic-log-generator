import json
import logging
import re
import uuid
from typing import Optional

from app.services.llm.base_llm_provider import BaseLLMProvider
from app.models.scenario.scenario_definition import ScenarioDefinition
from app.dto.scenario_request import ScenarioPlanningRequest

logger = logging.getLogger(__name__)

# Valid event types per service — single source of truth
VALID_EVENT_TYPES: dict[str, list[str]] = {
    "BIGQUERY": ["QUERYJOB", "LOADJOB", "EXTRACTJOB", "TABLEREAD", "TABLECHANGE", "DATASETOPERATION"],
    "DATAPROC": ["JOBSUBMIT", "JOBSTATUSUPDATE", "CLUSTERCREATE", "CLUSTERDELETE", "SPARKAPPLICATION"],
    "PUBSUB": ["MESSAGEPUBLISH", "MESSAGEACK", "SUBSCRIPTIONPULL", "SUBSCRIPTIONCREATE", "TOPICCREATE", "SUBSCRIPTIONERROR"],
    "CLOUD_FUNCTIONS": ["FUNCTIONINVOKE", "FUNCTIONCOMPLETE", "FUNCTIONERROR", "FUNCTIONTIMEOUT", "FUNCTIONCOLDSTART"],
    "CLOUD_STORAGE": ["OBJECTCREATE", "OBJECTREAD", "OBJECTDELETE", "BUCKETCREATE", "ACCESSDENIED"],
    "NETWORKING": ["VPCFLOW", "FIREWALLRULEHIT", "LOADBALANCERREQUEST", "VPNTUNNELEVENT"],
}

VALID_SERVICE_TYPES = list(VALID_EVENT_TYPES.keys())


class ScenarioPlannerService:
    """Service for planning multiservice scenarios using LLM."""

    MAX_RETRIES = 3

    def __init__(self, llm_provider: BaseLLMProvider):
        self.llm_provider = llm_provider

    async def plan_scenario(self, request: ScenarioPlanningRequest) -> ScenarioDefinition:
        """
        Use LLM to generate a multiservice scenario definition from user description.
        Includes retry logic, JSON fence stripping, and post-parse validation.
        """
        logger.info("=" * 80)
        logger.info("Planning multi-service scenario with LLM")
        logger.info(f"Provider : {self.llm_provider.get_provider_name()}")
        logger.info(f"Model    : {self.llm_provider.get_model_name()}")
        logger.info(f"Desc     : {request.description[:100]}...")
        logger.info(f"Target   : {request.target_log_count} logs")
        logger.info(f"Duration : {request.duration_minutes} minutes")
        logger.info("=" * 80)

        system_prompt = self._build_system_prompt(request)
        user_prompt = self._build_user_prompt(request)
        last_error: Optional[Exception] = None

        for attempt in range(1, self.MAX_RETRIES + 1):
            logger.info(f"LLM attempt {attempt}/{self.MAX_RETRIES}")
            try:
                llm_response = await self.llm_provider.generate(
                    prompt=user_prompt,
                    system_prompt=system_prompt,
                    temperature=0.3,
                    max_tokens=4000,
                )

                logger.info(
                    f"LLM raw response length: {len(llm_response.content)} chars | "
                    f"tokens_used: {llm_response.tokens_used}"
                )

                scenario_data = self._extract_json(llm_response.content)
                scenario = self._validate_and_fix(scenario_data, request)

                logger.info(f"Scenario planned: '{scenario.name}' | steps={len(scenario.steps)}")
                logger.info(f"Services: {self._get_unique_services(scenario)}")
                return scenario

            except (json.JSONDecodeError, ValueError, KeyError) as e:
                last_error = e
                logger.warning(f"Attempt {attempt} failed: {type(e).__name__}: {e}")
                if attempt < self.MAX_RETRIES:
                    user_prompt = self._build_retry_prompt(user_prompt, attempt)
            except Exception as e:
                last_error = e
                logger.error(f"Attempt {attempt} unexpected error: {e}", exc_info=True)
                if attempt < self.MAX_RETRIES:
                    user_prompt = self._build_retry_prompt(user_prompt, attempt)

        raise ValueError(
            f"LLM failed to produce valid scenario after {self.MAX_RETRIES} attempts. "
            f"Last error: {last_error}"
        )

    # -------------------------------------------------------------------------
    # JSON extraction
    # -------------------------------------------------------------------------
    from typing import Dict, Any

    def _extract_json(self, raw_content: str) -> Dict[str, Any]:
        """Extract JSON from LLM response with aggressive cleanup"""

        # ✅ Strip markdown fences
        content = re.sub(r'```(?:json)?\s*\n?', '', raw_content)
        content = re.sub(r'```\s*$', '', content, flags=re.MULTILINE)

        # ✅ Aggressive whitespace cleanup
        content = re.sub(r'\s+', ' ', content)

        # ✅ Find outermost JSON object
        json_match = re.search(r'\{.*\}', content, re.DOTALL)
        if not json_match:
            raise ValueError("No JSON object found")

        json_str = json_match.group(0)

        try:
            data = json.loads(json_str)
            logger.info(f"JSON extracted successfully: {len(json_str)} chars")
            return data
        except json.JSONDecodeError as e:
            logger.error(f"JSON decode failed: {e}")
            logger.error(f"Raw content preview: {json_str[:500]}...")
            raise

    def _camel_to_snake(self, key: str) -> str:
        """Convert camelCase → snake_case"""
        return re.sub(r'(?<!^)(?=[A-Z])', '_\\g<0>', key).lower()

    def _fix_camel_case(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Recursively convert camelCase keys to snake_case"""
        if isinstance(data, dict):
            fixed = {}
            for k, v in data.items():
                snake_key = self._camel_to_snake(k)
                fixed[snake_key] = self._fix_camel_case(v)
            return fixed
        elif isinstance(data, list):
            return [self._fix_camel_case(item) for item in data]
        else:
            return data

    # -------------------------------------------------------------------------
    # Validation & auto-fix
    # -------------------------------------------------------------------------

    def _validate_and_fix(self, scenario_data: dict, request: ScenarioPlanningRequest) -> ScenarioDefinition:
        """Convert camelCase → snake_case + validate/fix"""

        # ✅ Convert ALL camelCase to snake_case recursively
        logger.info("Converting camelCase → snake_case")
        scenario_data = self._fix_camel_case(scenario_data)

        # ✅ Auto-generate scenario_id if missing
        if "scenario_id" not in scenario_data:
            scenario_data["scenario_id"] = f"scenario-{uuid.uuid4().hex[:8]}"

        logger.info(f"Fixed scenario data preview: {list(scenario_data.keys())}")

        # Fix each step
        for i, step in enumerate(scenario_data.get("steps", [])):
            # ✅ Generate step_id if missing
            if "step_id" not in step:
                step["step_id"] = f"step-{uuid.uuid4().hex[:8]}"

            # ✅ Validate service_type (case-insensitive, full match)
            service_type = step.get("service_type", "").upper()
            if service_type not in VALID_SERVICE_TYPES:
                logger.warning(f"Invalid service_type '{service_type}' → defaulting to PUBSUB")
                step["service_type"] = "PUBSUB"
            else:
                step["service_type"] = service_type

            # ✅ Validate event_type against service
            event_type = step.get("event_type", "").upper()
            valid_events = VALID_EVENT_TYPES.get(step["service_type"], [])
            if event_type not in valid_events:
                logger.warning(f"Invalid event_type '{event_type}' for {step['service_type']} → using first valid")
                step["event_type"] = valid_events[0]
            else:
                step["event_type"] = event_type

            # ✅ Clamp rates
            step["error_rate"] = max(0.0, min(0.3, step.get("error_rate", 0.05)))
            step["warning_rate"] = max(0.0, min(0.5, step.get("warning_rate", 0.10)))

            # ✅ Fix depends_on (match against actual step_ids)
            step["depends_on"] = [
                d for d in step.get("depends_on", [])
                if any(s.get("step_id") == d for s in scenario_data.get("steps", []))
            ]

            logger.debug(f"Fixed step {i}: {step['step_id']} → {step['service_type']}.{step['event_type']}")

        # ✅ Rescale log counts
        total = sum(step.get("log_count", 0) for step in scenario_data.get("steps", []))
        if abs(total - request.target_log_count) > 10:  # Tolerance
            logger.info(f"Rescaling logs: {total} → {request.target_log_count}")
            scale = request.target_log_count / total if total > 0 else 1.0
            for step in scenario_data["steps"]:
                step["log_count"] = int(step.get("log_count", 0) * scale)
            # Last step gets remainder
            scenario_data["steps"][-1]["log_count"] += request.target_log_count - sum(
                s.get("log_count", 0) for s in scenario_data["steps"]
            )

        logger.info(
            f"Final validation: {len(scenario_data['steps'])} steps, {sum(s.get('log_count', 0) for s in scenario_data['steps'])} logs")

        return ScenarioDefinition.model_validate(scenario_data)
    # -------------------------------------------------------------------------
    # Prompt builders
    # -------------------------------------------------------------------------

    def _build_system_prompt(self, request: ScenarioPlanningRequest) -> str:
        enabled_str = ", ".join(request.enabled_services)

        # BUG FIX 3: use actual \n newline not literal \\n string
        event_types_section = "\n".join(
            f"  - {svc}: {', '.join(VALID_EVENT_TYPES[svc])}"
            for svc in request.enabled_services
            if svc in VALID_EVENT_TYPES
        )

        return f"""You are an expert GCP cloud architect. Your ONLY job is to output a single valid JSON object describing a multi-service GCP log generation workflow.

Enabled Services: {enabled_str}

Valid serviceType → eventType mappings (you MUST use only these exact values):
{event_types_section}

STRICT Rules — violation will cause a system error:
1. Use SNAKE_CASE field names (scenario_id, step_id, service_type, NOT camelCase)
2. Output ONLY raw JSON — no markdown, no code fences (```), no explanation text
3. Every step's serviceType MUST be from the enabled services list above
4. Every step's eventType MUST be from that service's valid list above
5. dependsOn must only reference stepIds defined earlier in the steps array
6. correlationKeys values must be either "generated" or "inherited"
7. Sum of ALL logCount values MUST equal exactly {request.target_log_count}
8. errorRate must be between 0.0 and 0.3
9. warningRate must be between 0.0 and 0.5
10. service_type MUST be exactly one of: {', '.join(enabled_str)}. Note: CLOUD_FUNCTIONS (with underscore), CLOUD_STORAGE (with underscore)
11. event_type MUST be valid for the service_type (see examples below)
12. FULL service names — never abbreviate (no "BQ", "DP", "PS")

Required JSON schema:
{{
  "scenarioId": "auto-generated-if-omitted",
  "name": "Short descriptive name",
  "description": "Detailed scenario description",
  "steps": [
    {{
      "stepId": "unique-step-id",
      "serviceType": "SERVICENAME",
      "eventType": "EVENTTYPE",
      "logCount": 1000,
      "dependsOn": ["previous-step-id"],
      "correlationKeys": {{"orderId": "generated", "traceId": "inherited"}},
      "errorRate": 0.05,
      "warningRate": 0.10,
      "delayFromPreviousMs": 150,
      "metadata": {{}}
    }}
  ],
  "globalSettings": {{"projectId": "my-project", "region": "us-central1"}},
  "timeRangeMinutes": {request.duration_minutes},
  "timestampPattern": "{request.timestamp_pattern}"
}}

Example of a valid 2-step scenario (for reference only — do NOT copy the log counts):
{{
  "scenarioId": "example-001",
  "name": "Payment Pipeline",
  "description": "Payment request published and processed by Cloud Function",
  "steps": [
    {{
      "stepId": "pubsub-publish-payment",
      "serviceType": "PUBSUB",
      "eventType": "MESSAGEPUBLISH",
      "logCount": 3000,
      "dependsOn": [],
      "correlationKeys": {{"orderId": "generated", "traceId": "generated"}},
      "errorRate": 0.02,
      "warningRate": 0.05,
      "delayFromPreviousMs": 0,
      "metadata": {{}}
    }},
    {{
      "stepId": "function-process-payment",
      "serviceType": "CLOUDFUNCTIONS",
      "eventType": "FUNCTIONINVOKE",
      "logCount": 2000,
      "dependsOn": ["pubsub-publish-payment"],
      "correlationKeys": {{"orderId": "inherited", "traceId": "inherited"}},
      "errorRate": 0.05,
      "warningRate": 0.10,
      "delayFromPreviousMs": 200,
      "metadata": {{}}
    }}
  ],
  "globalSettings": {{"projectId": "payments-prod", "region": "us-central1"}},
  "timeRangeMinutes": 60,
  "timestampPattern": "STEADYSTREAM"
}}"""

    def _build_user_prompt(self, request: ScenarioPlanningRequest) -> str:
        return f"""Design a multi-service GCP workflow for the following business scenario.

Business Scenario:
{request.description}

Requirements:
- Target total log count: {request.target_log_count} (the sum of ALL step logCounts MUST equal this exactly)
- Time span: {request.duration_minutes} minutes
- Enabled services: {", ".join(request.enabled_services)}
- Default error rate: {request.error_rate * 100:.1f}%
- Default warning rate: {request.warning_rate * 100:.1f}%

Instructions:
1. Identify which of the enabled GCP services are involved
2. Design a realistic workflow with proper service sequencing
3. Add cross-service correlation (traceId, orderId, userId, etc.)
4. Distribute the {request.target_log_count} logs across steps proportionally
5. Add realistic delayFromPreviousMs between dependent steps

Return the complete JSON object now. No other text."""

    def _build_retry_prompt(self, original_prompt: str, attempt: int) -> str:
        return (
            original_prompt
            + f"\n\n[RETRY ATTEMPT {attempt + 1}] "
            "Your previous response could not be parsed as valid JSON. "
            "You MUST return ONLY a raw JSON object — no markdown, no code fences, "
            "no explanation. Start your response with { and end with }."
        )

    def _get_unique_services(self, scenario: ScenarioDefinition) -> list[str]:
        return list({step.service_type for step in scenario.steps})
