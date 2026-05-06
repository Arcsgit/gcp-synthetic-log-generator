from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import logs, replay, scenarios  # Add scenarios
from app.core.logging import setup_logging
from app.core.config import settings

setup_logging(
    log_level=settings.log_level,
    log_to_file=settings.log_to_file,
    log_file_path=settings.log_file_path
)

app = FastAPI(
    title=settings.app_name,
    version=settings.version,
    description="GCP synthetic log generator with multi-service scenario support"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(logs.router, prefix="/api/v1/logs", tags=["Single Service Generation"])
app.include_router(replay.router, prefix="/api/v1/logs", tags=["Log Replay"])
app.include_router(scenarios.router, prefix="/api/v1/scenarios", tags=["Multi-Service Scenarios"])

@app.get("/")
async def root():
    return {
        "message": "GCP Log Generator API",
        "version": settings.version,
        "features": [
            "Single-service log generation",
            "Multi-service scenario generation",
            "Log replay with time compression",
            "JSON to CSV/Parquet conversion"
        ],
        "endpoints": {
            "single_service": "/api/v1/logs",
            "multi_service": "/api/v1/scenarios",
            "replay": "/api/v1/logs/replay",
            "docs": "/docs"
        }
    }

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "gcp-log-generator",
        "version": settings.version
    }
