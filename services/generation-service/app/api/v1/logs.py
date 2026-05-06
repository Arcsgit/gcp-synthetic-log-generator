"""API routes for log generation"""

from fastapi import APIRouter, HTTPException, Depends, Query
from datetime import datetime
import time
import logging

from app.dto.generation_request import GenerationRequest
from app.dto.generation_response import GenerationResponse
from app.services.log_generator_service import LogGeneratorService
from app.core.service_registry import service_registry

router = APIRouter()
logger = logging.getLogger(__name__)

def get_log_generator_service(
    use_enhanced: bool = Query(
        False,
        description="Use enhanced generators (v2) with richer logs"
    )
) -> LogGeneratorService:
    return LogGeneratorService(use_enhanced_by_default=use_enhanced)


@router.post("/generate", response_model=GenerationResponse)
async def generate_logs(
        request: GenerationRequest,
        service: LogGeneratorService = Depends(get_log_generator_service)
):
    """
    Generate synthetic GCP audit logs.

    **Query Parameters:**
    - **use_enhanced**: Use V2 generators with 60+ fields (default: false)

    **Request Parameters:**
    - **service_type**: GCP service (BIGQUERY, DATAPROC, PUBSUB, CLOUD_STORAGE, etc.)
    - **total_logs**: Total number of logs to generate (modern mode)
    - **logs_per_type**: Logs per event type — legacy mode, kept for compatibility
    - **error_rate**: Error injection rate (0.0–0.20, default: 0.05)
    - **warning_rate**: Warning rate (0.0–0.30, default: 0.10)
    - **timestamp_pattern**: STEADY_STREAM | BURST_LOAD | etc.
    - **time_range_minutes**: Time range for timestamps (1–1440)
    - **output_file_name**: Custom output filename (optional)
    - **seed**: Random seed for reproducibility (optional)
    """
    logger.info(
        f"Log generation request — Service: {request.service_type}, "
        f"Total logs: {request.total_logs}, "
        f"Logs per type: {request.logs_per_type}, "
        f"Seed: {request.seed}"
    )

    start_time = time.time()

    try:
        response = service.generate_logs(request)
        execution_time = int((time.time() - start_time) * 1000)
        response.execution_time_ms = execution_time

        logger.info(
            f"Completed — Total: {response.total_logs_generated}, "
            f"Time: {execution_time}ms, Output: {response.output_file}"
        )
        return response

    except ValueError as e:
        logger.warning(f"⚠Validation error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))

    except RuntimeError as e:
        logger.error(f"Generation error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate logs: {str(e)}"
        )


@router.get("/services")
async def get_supported_services():
    """
    List all registered GCP services with full metadata.
    Reads directly from service_registry — always up to date.
    """
    all_services = service_registry.get_all_services()
    enabled_ids = service_registry.get_enabled_service_ids()

    return {
        "services": enabled_ids,
        "all_services": [_service_to_response(svc) for svc in all_services],
        "enabled_count": len(enabled_ids),
        "total_count": len(all_services),
        "timestamp": datetime.now().isoformat()
    }


@router.get("/services/{service_type}")
async def get_service_info(service_type: str):
    """
    Get full metadata for a specific GCP service.
    Reads directly from service_registry — never stale.
    """
    try:
        svc = service_registry.get_service(service_type.upper())
    except ValueError:
        raise HTTPException(
            status_code=404,
            detail={
                "error": f"Service '{service_type}' not found.",
                "available_services": service_registry.get_enabled_service_ids()
            }
        )

    logger.info(f"Service info requested: {service_type.upper()}")
    return _service_to_response(svc)


def _service_to_response(svc) -> dict:
    """
    Convert a ServiceMetadata object into a clean API response dict.
    This is the single place that controls the /services response shape.
    """
    return {
        "service_id":        svc.service_id,
        "name":              svc.display_name,
        "description":       svc.description,
        "enabled":           svc.enabled,
        "supported":         svc.enabled,
        "status":            "Available" if svc.enabled else "Coming Soon",
        "event_type_count":  svc.get_event_type_count(),
        "total_weight":      svc.get_total_weight(),
        "event_types": [
            {
                "event_id":          et.event_id,
                "display_name":      et.display_name,
                "description":       et.description,
                "typical_frequency": et.typical_frequency,
                "weight":            et.weight
            }
            for et in svc.event_types
        ]
    }


@router.get("/health")
async def health_check(
        service: LogGeneratorService = Depends(get_log_generator_service)
):
    """Health check — returns service health and registry summary."""
    health = service.health_check()
    health["registry"] = service_registry.summary()
    return health


@router.get("/")
async def api_info():
    """API metadata and available endpoints."""
    return {
        "name": "GCP Log Generator API",
        "version": "2.0.0",
        "description": "Generate synthetic GCP audit logs for testing and development",
        "endpoints": {
            "POST /generate":              "Generate logs (add ?use_enhanced=true for V2 rich logs)",
            "GET  /services":              "List all registered services",
            "GET  /services/{service_type}": "Get full service metadata",
            "GET  /health":                "Health check with registry summary",
            "GET  /":                      "API information"
        },
        "documentation": "/docs",
        "timestamp": datetime.now().isoformat()
    }
