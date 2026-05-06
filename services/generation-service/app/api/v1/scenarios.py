import logging
import time
from datetime import datetime

from fastapi import APIRouter, HTTPException

from app.core.config import settings
from app.dto.scenario_request import ScenarioPlanningRequest
from app.dto.scenario_response import ScenarioPlanningResponse, ScenarioGenerationResponse
from app.models.scenario.scenario_definition import ScenarioDefinition
from app.services.llm.ollama_provider import OllamaProvider
from app.services.llm.openai_provider import OpenAIProvider
from app.services.llm.vertex_ai_provider import VertexAIProvider
from app.services.llm.openrouter_provider import OpenRouterProvider
from app.services.llm.aimlapi_provider import AIMLAPIProvider
from app.services.scenario_orchestrator_service import ScenarioOrchestratorService
from app.services.scenario_planner_service import ScenarioPlannerService

router = APIRouter()
logger = logging.getLogger(__name__)


def get_llm_provider(provider_name: str, model: str):
    """Factory to get LLM provider based on configuration."""
    if provider_name == "openai":
        if not settings.openai_api_key:
            raise ValueError("OpenAI API key not configured")
        return OpenAIProvider(
            api_key=settings.openai_api_key,
            model=model,
            base_url=settings.openai_base_url,
        )
    elif provider_name == "ollama":
        return OllamaProvider(
            base_url=settings.ollama_base_url,
            model=model,
        )
    elif provider_name == "vertexai":
        if not settings.vertex_project_id or not settings.vertex_access_token:
            raise ValueError("Vertex AI credentials not configured")
        return VertexAIProvider(
            project_id=settings.vertex_project_id,
            location=settings.vertex_location,
            model=model,
            access_token=settings.vertex_access_token,
        )
    elif provider_name == "openrouter":
        if not settings.openrouter_api_key:
            raise ValueError("OpenRouter API key not configured")
        return OpenRouterProvider(
            api_key=settings.openrouter_api_key,
            model=model,
            base_url=settings.openrouter_base_url,
            site_url=settings.openrouter_site_url,
            app_name=settings.openrouter_app_name,
        )
    elif provider_name == "aimlapi":
        if not settings.aimlapi_api_key:
            raise ValueError("AI/ML API key not configured")
        return AIMLAPIProvider(
            api_key=settings.aimlapi_api_key,
            model=model,
            base_url=settings.aimlapi_base_url,
        )
    else:
        raise ValueError(f"Unknown LLM provider: {provider_name}")


@router.get("/info")
async def get_scenario_info():
    """Get information about scenario generation capabilities."""
    return {
        "name": "Multi-Service Scenario Generator",
        "description": "Generate correlated logs across multiple GCP services using LLM-driven scenario planning",
        "capabilities": {
            "supported_services": ["BIGQUERY", "DATAPROC", "PUBSUB", "CLOUDFUNCTIONS", "CLOUDSTORAGE", "NETWORKING"],
            "llm_providers": ["openai", "ollama", "vertexai", "aimlapi", "openrouter"],
            "max_steps": settings.max_scenario_steps,
            "correlation_features": [
                "Cross-service trace IDs",
                "Business key propagation (orderId, userId, etc.)",
                "Dependency-based sequencing",
                "Realistic timing delays (delayFromPreviousMs applied)",
            ],
        },
        "endpoints": {
            "plan": "Plan scenario using LLM — returns JSON definition",
            "generate": "Generate logs from scenario definition",
            "plan-and-generate": "Plan and generate in one call",
            "examples": "Get example scenarios",
        },
        "workflow": [
            "1. User provides natural language scenario description",
            "2. LLM generates structured scenario with steps and dependencies",
            "3. Orchestrator executes steps in topological order",
            "4. Logs are generated with correlation across services",
            "5. Combined output file created with all services",
        ],
    }


@router.post("/plan", response_model=ScenarioPlanningResponse)
async def plan_scenario(request: ScenarioPlanningRequest):
    """
    Plan a multi-service scenario using LLM.

    - Takes natural language description of business scenario
    - Uses LLM to generate structured scenario definition
    - Returns scenario with service steps and dependencies
    - Does NOT generate logs yet — just planning
    """
    logger.info(f"Planning scenario with {request.llm_provider}")
    try:
        llm_provider = get_llm_provider(request.llm_provider, request.llm_model)
        planner = ScenarioPlannerService(llm_provider)
        scenario = await planner.plan_scenario(request)

        return ScenarioPlanningResponse(
            message="Scenario planned successfully",
            scenario=scenario,
            llm_provider=request.llm_provider,
            llm_model=request.llm_model,
            tokens_used=None,  # planner doesn't surface tokens yet — see enhancement
            created_at=datetime.now(),
        )
    except ValueError as e:
        logger.error(f"Configuration/validation error: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error planning scenario: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to plan scenario: {str(e)}")


@router.post("/generate", response_model=ScenarioGenerationResponse)
async def generate_from_scenario(scenario: ScenarioDefinition):
    """
    Generate logs from a pre-defined scenario definition.

    - Takes a complete scenario definition (from /plan or manually crafted)
    - Executes all steps with proper dependency ordering
    - Generates correlated logs across multiple services
    """
    logger.info(f"Generating logs for scenario: {scenario.name}")
    start_time = time.time()
    try:
        if not scenario.steps:
            raise ValueError("Scenario must have at least one step")
        if len(scenario.steps) > settings.max_scenario_steps:
            raise ValueError(f"Scenario exceeds maximum steps: {settings.max_scenario_steps}")

        orchestrator = ScenarioOrchestratorService()
        result = await orchestrator.execute_scenario(scenario)
        result["executionTimeMs"] = int((time.time() - start_time) * 1000)
        return ScenarioGenerationResponse(**result)
    except ValueError as e:
        logger.error(f"Validation error: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error generating logs: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to generate logs: {str(e)}")


@router.post("/plan-and-generate", response_model=ScenarioGenerationResponse)
async def plan_and_generate(request: ScenarioPlanningRequest):
    """
    Plan AND generate logs in one request (convenience endpoint).

    - Uses LLM to plan scenario from description
    - Immediately executes the scenario
    - Returns generated log output
    """
    logger.info(f"Plan-and-generate for: {request.description[:50]}...")
    start_time = time.time()
    try:
        # Step 1 — Plan
        llm_provider = get_llm_provider(request.llm_provider, request.llm_model)
        planner = ScenarioPlannerService(llm_provider)
        scenario = await planner.plan_scenario(request)
        logger.info(f"Scenario planned: {scenario.name}")

        # Step 2 — Generate
        orchestrator = ScenarioOrchestratorService()
        result = await orchestrator.execute_scenario(scenario)
        result["executionTimeMs"] = int((time.time() - start_time) * 1000)
        return ScenarioGenerationResponse(**result)
    except ValueError as e:
        logger.error(f"Validation error: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error in plan-and-generate: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/examples")
async def get_example_scenarios():
    """Get pre-built example scenario descriptions."""
    return {
        "examples": [
            {
                "name": "E-commerce Checkout",
                "description": "Complete order processing pipeline from cart to fulfillment. Users add items to cart, checkout triggers payment processing, inventory update, and shipping notification.",
                "services": ["PUBSUB", "CLOUDFUNCTIONS", "BIGQUERY", "CLOUDSTORAGE"],
                "typical_log_count": 5000,
            },
            {
                "name": "IoT Telemetry Pipeline",
                "description": "IoT devices send telemetry data which is ingested via PubSub, processed by Cloud Functions, stored in BigQuery for analytics, and archived to Cloud Storage.",
                "services": ["PUBSUB", "CLOUDFUNCTIONS", "BIGQUERY", "DATAPROC", "CLOUDSTORAGE"],
                "typical_log_count": 20000,
            },
            {
                "name": "Streaming Analytics",
                "description": "Real-time clickstream data from web and mobile apps flows through PubSub, gets processed by Dataproc Spark jobs, results written to BigQuery for dashboards.",
                "services": ["PUBSUB", "DATAPROC", "BIGQUERY"],
                "typical_log_count": 15000,
            },
            {
                "name": "Financial Payment Processing",
                "description": "Real-time payment authorization. Payment requests published to PubSub, Cloud Functions validate and authorize, BigQuery records transactions, daily settlement batches exported to Cloud Storage.",
                "services": ["PUBSUB", "CLOUDFUNCTIONS", "BIGQUERY", "CLOUDSTORAGE"],
                "typical_log_count": 10000,
            },
            {
                "name": "Data Warehouse ETL",
                "description": "Nightly ETL job extracts data from Cloud Storage, processes with Dataproc, loads into BigQuery, and generates summary reports.",
                "services": ["CLOUDSTORAGE", "DATAPROC", "BIGQUERY"],
                "typical_log_count": 8000,
            },
            {
                "name": "ML Training Pipeline",
                "description": "Feature data exported from BigQuery to Cloud Storage, Dataproc runs distributed training, model artifacts uploaded to Cloud Storage, Cloud Functions trigger downstream deployment.",
                "services": ["BIGQUERY", "CLOUDSTORAGE", "DATAPROC", "CLOUDFUNCTIONS"],
                "typical_log_count": 12000,
            },
        ]
    }
