"""API routes for multi-service scenario planning and generation"""

from fastapi import APIRouter, HTTPException, Depends
import time
import logging
from datetime import datetime

from app.dto.scenario_request import ScenarioPlanningRequest
from app.dto.scenario_response import (
    ScenarioPlanningResponse,
    ScenarioGenerationResponse
)
from app.models.scenario.scenario_definition import ScenarioDefinition
from app.services.scenario_planner_service import ScenarioPlannerService
from app.services.scenario_orchestrator_service import ScenarioOrchestratorService
from app.services.llm.openai_provider import OpenAIProvider
from app.services.llm.ollama_provider import OllamaProvider
from app.services.llm.vertex_ai_provider import VertexAIProvider
from app.services.llm.openrouter_provider import OpenRouterProvider
from app.services.llm.aimlapi_provider import AIMLAPIProvider
from app.core.config import settings

router = APIRouter()
logger = logging.getLogger(__name__)


def get_llm_provider(provider_name: str, model: str):
    """Factory to get LLM provider based on configuration"""

    if provider_name == "openai":
        if not settings.openai_api_key:
            raise ValueError("OpenAI API key not configured")
        return OpenAIProvider(
            api_key=settings.openai_api_key,
            model=model,
            base_url=settings.openai_base_url
        )
    elif provider_name == "ollama":
        return OllamaProvider(
            base_url=settings.ollama_base_url,
            model=model
        )
    elif provider_name == "vertex_ai":
        if not settings.vertex_project_id or not settings.vertex_access_token:
            raise ValueError("Vertex AI credentials not configured")
        return VertexAIProvider(
            project_id=settings.vertex_project_id,
            location=settings.vertex_location,
            model=model,
            access_token=settings.vertex_access_token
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


@router.post("/plan", response_model=ScenarioPlanningResponse)
async def plan_scenario(request: ScenarioPlanningRequest):
    """
    Plan a multi-service scenario using LLM.

    **Process:**
    1. Takes natural language description of business scenario
    2. Uses LLM to generate structured scenario definition
    3. Returns scenario with service steps and dependencies
    4. Does NOT generate logs yet - just planning

    **Use this when:**
    - You want to see the scenario plan before generating logs
    - You want to modify the scenario before execution
    - You're testing different scenario designs

    **Next step:** Use `/scenarios/generate` with the returned scenario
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
            tokens_used=None,
            created_at=datetime.now()
        )

    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        raise HTTPException(status_code=400, detail=str(e))

    except Exception as e:
        logger.error(f"Error planning scenario: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to plan scenario: {str(e)}")


@router.post("/generate", response_model=ScenarioGenerationResponse)
async def generate_from_scenario(scenario: ScenarioDefinition):
    """
    Generate logs from a pre-defined scenario.

    **Process:**
    1. Takes a complete scenario definition (from `/plan` or manual)
    2. Executes all steps with proper dependencies
    3. Generates correlated logs across multiple services
    4. Returns combined log file with all services

    **Use this when:**
    - You have a scenario definition (from `/plan` or custom)
    - You want to execute it and generate logs
    - You need reproducible multi-service log generation
    """
    logger.info(f"Generating logs for scenario: {scenario.name}")

    start_time = time.time()

    try:
        if not scenario.steps:
            raise ValueError("Scenario must have at least one step")

        if len(scenario.steps) > settings.max_scenario_steps:
            raise ValueError(f"Scenario exceeds maximum steps ({settings.max_scenario_steps})")
        orchestrator = ScenarioOrchestratorService()
        result = await orchestrator.execute_scenario(scenario)
        execution_time = int((time.time() - start_time) * 1000)
        result["execution_time_ms"] = execution_time
        return ScenarioGenerationResponse(**result)
    except ValueError as e:
        logger.error(f"❌ Validation error: {e}")
        raise HTTPException(status_code=400, detail=str(e))

    except Exception as e:
        logger.error(f"Error generating logs: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to generate logs: {str(e)}")

@router.post("/plan-and-generate", response_model=ScenarioGenerationResponse)
async def plan_and_generate(request: ScenarioPlanningRequest):
    """
    Plan AND generate logs in one request (convenience endpoint).

    **Process:**
    1. Uses LLM to plan scenario from description
    2. Immediately executes the scenario
    3. Generates and returns logs

    **Use this when:**
    - You want quick end-to-end generation
    - You trust the LLM to create a good scenario
    - You don't need to review the scenario first

    **This combines:** `/plan` → `/generate` into one call
    """
    logger.info(f"Plan and generate for: {request.description[:50]}...")

    start_time = time.time()

    try:
        # Step 1: Plan
        llm_provider = get_llm_provider(request.llm_provider, request.llm_model)
        planner = ScenarioPlannerService(llm_provider)
        scenario = await planner.plan_scenario(request)
        logger.info(f"Scenario planned: {scenario.name}")

        # Step 2: Generate
        orchestrator = ScenarioOrchestratorService()
        result = await orchestrator.execute_scenario(scenario)
        execution_time = int((time.time() - start_time) * 1000)
        result["execution_time_ms"] = execution_time
        return ScenarioGenerationResponse(**result)

    except ValueError as e:
        logger.error(f"Error: {e}")
        raise HTTPException(status_code=400, detail=str(e))

    except Exception as e:
        logger.error(f"Error in plan-and-generate: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/examples")
async def get_example_scenarios():
    """
    Get example scenario descriptions and definitions.
    **Returns:** Pre-built examples for common use cases
    """
    return {
        "examples": [
            {
                "name": "E-commerce Checkout",
                "description": "Complete order processing pipeline from cart to fulfillment. Users add items to cart, checkout triggers payment processing, inventory update, and shipping notification.",
                "services": ["PUBSUB", "CLOUD_FUNCTIONS", "BIGQUERY", "CLOUD_STORAGE"],
                "typical_log_count": 5000
            },
            {
                "name": "IoT Telemetry Pipeline",
                "description": "IoT devices send telemetry data which is ingested via Pub/Sub, processed by Cloud Functions, stored in BigQuery for analytics, and archived to Cloud Storage.",
                "services": ["PUBSUB", "CLOUD_FUNCTIONS", "BIGQUERY", "DATAPROC", "CLOUD_STORAGE"],
                "typical_log_count": 20000
            },
            {
                "name": "Streaming Analytics",
                "description": "Real-time clickstream data from web and mobile apps flows through Pub/Sub, gets processed by Dataproc Spark jobs, results written to BigQuery for dashboards.",
                "services": ["PUBSUB", "DATAPROC", "BIGQUERY"],
                "typical_log_count": 15000
            },
            {
                "name": "Financial Payment Processing",
                "description": "Real-time payment authorization system. Payment requests published to Pub/Sub, Cloud Functions validate and authorize, BigQuery records transactions, daily settlement batches exported to Cloud Storage.",
                "services": ["PUBSUB", "CLOUD_FUNCTIONS", "BIGQUERY", "CLOUD_STORAGE"],
                "typical_log_count": 10000
            },
            {
                "name": "Data Warehouse ETL",
                "description": "Nightly ETL job extracts data from Cloud Storage, processes with Dataproc, loads into BigQuery, and generates summary reports.",
                "services": ["CLOUD_STORAGE", "DATAPROC", "BIGQUERY"],
                "typical_log_count": 8000
            }
        ]
    }


@router.get("/info")
async def get_scenario_info():
    """Get information about scenario generation capabilities"""

    return {
        "name": "Multi-Service Scenario Generator",
        "description": "Generate correlated logs across multiple GCP services using LLM-driven scenario planning",
        "capabilities": {
            "supported_services": ["BIGQUERY", "DATAPROC", "PUBSUB", "CLOUD_FUNCTIONS", "CLOUD_STORAGE", "NETWORKING"],
            "llm_providers": ["openai", "ollama", "vertex_ai"],
            "max_steps": settings.max_scenario_steps,
            "correlation_features": [
                "Cross-service trace IDs",
                "Business key propagation (order_id, user_id, etc.)",
                "Dependency-based sequencing",
                "Realistic timing delays"
            ]
        },
        "endpoints": {
            "/plan": "Plan scenario using LLM (returns JSON definition)",
            "/generate": "Generate logs from scenario definition",
            "/plan-and-generate": "Plan and generate in one call",
            "/examples": "Get example scenarios"
        },
        "workflow": [
            "1. User provides natural language scenario description",
            "2. LLM generates structured scenario with steps and dependencies",
            "3. Orchestrator executes steps in order",
            "4. Logs are generated with correlation across services",
            "5. Combined output file created with all services"
        ]
    }
