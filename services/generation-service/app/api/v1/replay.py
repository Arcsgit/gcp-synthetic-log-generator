"""API routes for log replay"""

from fastapi import APIRouter, HTTPException, Depends
import time
import logging

from app.dto.replay_request import ReplayRequest
from app.dto.replay_response import ReplayResponse
from app.services.replay_service import ReplayService

router = APIRouter()
logger = logging.getLogger(__name__)


def get_replay_service() -> ReplayService:
    """Dependency injection for ReplayService"""
    return ReplayService()


@router.post("/replay", response_model=ReplayResponse)
async def replay_logs(
        request: ReplayRequest,
        service: ReplayService = Depends(get_replay_service)
):
    """
    Replay previously generated logs with updated timestamps

    **Request Parameters:**
    - **input_file**: Path to input log file (relative to output directory)
    - **output_file**: Path to output log file (relative to output directory)
    - **speed_multiplier**: Speed factor for timestamp compression (default: 1.0)
      - 1.0 = real-time (1 hour → 1 hour)
      - 10.0 = 10x faster (1 hour → 6 minutes)
      - 100.0 = 100x faster (1 hour → 36 seconds)

    **Process:**
    1. Reads logs from input file
    2. Adjusts timestamps based on speed multiplier
    3. Maintains relative time gaps between events
    4. Writes replayed logs to output file

    **Use Cases:**
    - Testing log processing pipelines
    - Simulating historical traffic patterns
    - Time-compressed demonstrations
    """
    logger.info(
        f"Replay request received - Input: {request.input_file}, "
        f"Output: {request.output_file}, Speed: {request.speed_multiplier}x"
    )

    start_time = time.time()

    try:
        # Replay logs (synchronous)
        response = service.replay_logs(request)

        # Update execution time
        execution_time = int((time.time() - start_time) * 1000)
        response.execution_time_ms = execution_time

        logger.info(
            f"Replay completed - Total: {response.total_logs_replayed}, "
            f"Execution: {execution_time}ms, Output: {response.output_file}"
        )

        return response

    except FileNotFoundError as e:
        logger.warning(f"File not found: {str(e)}")
        raise HTTPException(
            status_code=404,
            detail=f"Input file not found: {str(e)}"
        )

    except ValueError as e:
        logger.warning(f"Validation error: {str(e)}")
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    except Exception as e:
        logger.error(f"Replay error: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to replay logs: {str(e)}"
        )


@router.get("/replay/info")
async def get_replay_info():
    """
    Get information about replay functionality

    Returns details about how replay works and example use cases.
    """
    return {
        "name": "Log Replay Service",
        "description": "Replay previously generated logs with time compression",
        "speed_multiplier_guide": {
            "1.0": "Real-time (no compression)",
            "10.0": "10x faster - 1 hour becomes 6 minutes",
            "60.0": "60x faster - 1 hour becomes 1 minute",
            "100.0": "100x faster - 1 hour becomes 36 seconds",
            "0.5": "Half speed (slow motion)"
        },
        "use_cases": [
            "Testing streaming log pipelines",
            "Simulating production traffic patterns",
            "Time-compressed demonstrations",
            "Debugging time-sensitive issues",
            "Load testing with realistic timing"
        ],
        "process": [
            "1. Read logs from input file",
            "2. Calculate time gaps between events",
            "3. Compress/expand gaps by speed multiplier",
            "4. Update all timestamps relative to replay start",
            "5. Write replayed logs to output file"
        ],
        "example_input_file": "output/bigquery_audit_logs_20251227_130000.json",
        "example_output_file": "replayed_logs.json"
    }
