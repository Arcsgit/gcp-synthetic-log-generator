"""Main log generator service that coordinates all GCP service generators"""

import logging
from typing import Dict, Any, Optional
from datetime import datetime

from app.dto.generation_request import GenerationRequest
from app.dto.generation_response import GenerationResponse
from app.core.config import settings
from app.services.bigquery_service_v2 import BigQueryGeneratorServiceV2
from app.services.cloud_functions_service_v2 import CloudFunctionsGeneratorServiceV2
from app.services.dataproc_service_v2 import DataprocGeneratorServiceV2
from app.services.cloud_storage_service_v2 import CloudStorageGeneratorServiceV2
from app.services.networking_service_v2 import NetworkingGeneratorServiceV2
from app.services.pubsub_service_v2 import PubSubGeneratorServiceV2

logger = logging.getLogger(__name__)

class LogGeneratorService:
    def __init__(
        self,
        service_versions: Optional[Dict[str, str]] = None,
        use_enhanced_by_default: bool = False
    ):
        self.service_versions = service_versions or {}
        self.use_enhanced_by_default = use_enhanced_by_default

        # Initialize service generators based on versions
        self.bigquery_generator = self._create_bigquery_generator()
        self.dataproc_generator = self._create_dataproc_generator()

        # Service registry mapping
        self.service_registry: Dict[str, Any] = {
            "BIGQUERY": self.bigquery_generator,
            "DATAPROC": self.dataproc_generator,
            "CLOUD_STORAGE": CloudStorageGeneratorServiceV2(output_directory=settings.output_directory),
            "PUBSUB": PubSubGeneratorServiceV2(output_directory=settings.output_directory),
            "CLOUD_FUNCTIONS": CloudFunctionsGeneratorServiceV2(output_directory=settings.output_directory),
            "NETWORKING": NetworkingGeneratorServiceV2(output_directory=settings.output_directory)

        }

        logger.info("LogGeneratorService initialized successfully")
        logger.info(f"Registered services: {list(self.service_registry.keys())}")
        self._log_service_versions()

    def _create_bigquery_generator(self):
        return BigQueryGeneratorServiceV2(output_directory=settings.output_directory)

    def _create_dataproc_generator(self):
        return DataprocGeneratorServiceV2(output_directory=settings.output_directory)

    def _get_service_version(self, service: str) -> str:
        return self.service_versions.get(service, "auto")

    def _log_service_versions(self):
        logger.info("=" * 60)
        logger.info("Service Generator Versions:")

        logger.info(f"  • BigQuery: v2 (Enhanced)")
        logger.info(f"  • DataProc: v2 (Enhanced)")
        logger.info(f"  • Cloud_Storage: v2 (Enhanced)")
        logger.info(f"  • PubSub: v2 (Enhanced)")
        logger.info(f"  • Cloud_Functions: v2 (Enhanced)")
        logger.info(f"  • Networking: v2 (Enhanced)")
        logger.info("=" * 60)

    def generate_logs(self, request: GenerationRequest) -> GenerationResponse:
        service_type = request.service_type.upper()

        logger.info("=" * 80)
        logger.info(f"Starting log generation for service: {service_type}")
        logger.info(f"Logs per type: {request.logs_per_type}")
        logger.info(f"Error rate: {request.error_rate * 100}%")
        logger.info(f"Warning rate: {request.warning_rate * 100}%")
        logger.info(f"Timestamp pattern: {request.timestamp_pattern}")
        logger.info("=" * 80)

        start_time = datetime.now()

        try:
            # Validate service type
            if service_type not in self.service_registry:
                available_services = ", ".join(self.service_registry.keys())
                error_msg = (
                    f"Unsupported service type: {service_type}. "
                    f"Available services: {available_services}"
                )
                logger.error(error_msg)
                raise ValueError(error_msg)

            # Get appropriate generator
            generator = self.service_registry[service_type]

            # Generate logs using service-specific generator
            response = generator.generate_logs(request)

            # Add overall execution time
            total_time = (datetime.now() - start_time).total_seconds()
            logger.info("=" * 80)
            logger.info(f"Log generation completed successfully!")
            logger.info(f"Service: {service_type}")
            logger.info(f"Total logs: {response.total_logs_generated}")
            logger.info(f"Output file: {response.output_file}")
            logger.info(f"Total execution time: {total_time:.2f}s")
            logger.info("=" * 80)

            return response

        except ValueError as ve:
            # Re-raise validation errors
            raise ve

        except Exception as e:
            error_msg = f"Failed to generate logs for {service_type}: {str(e)}"
            logger.error(error_msg, exc_info=True)
            raise RuntimeError(error_msg) from e

    def get_supported_services(self) -> list:
        """Get list of supported GCP services"""
        return list(self.service_registry.keys())

    def get_service_info(self, service_type: str) -> Dict[str, Any]:
        service_type = service_type.upper()

        if service_type not in self.service_registry:
            raise ValueError(f"Unsupported service type: {service_type}")

        # Determine if using enhanced version
        is_enhanced = isinstance(
            self.service_registry[service_type],
            (BigQueryGeneratorServiceV2,DataprocGeneratorServiceV2, CloudStorageGeneratorServiceV2, PubSubGeneratorServiceV2)  # Add more v2 services as they're built
        )

        service_info = {
            "BIGQUERY": {
                "name": "BigQuery",
                "description": "Google BigQuery data warehouse audit logs",
                "version": "v2 (Enhanced)" if is_enhanced else "v1 (Legacy)",
                "fields_count": "60+" if is_enhanced else "8",
                "event_types": [
                    "QUERY_JOB",
                    "LOAD_JOB",
                    "EXTRACT_JOB",
                    "TABLE_READ",
                    "TABLE_CHANGE",
                    "DATASET_OPERATION"
                ],
                "supported": True,
                "features": [
                    "Real SQL queries from templates",
                    "Authentic user agents",
                    "Full GCP audit log structure",
                    "JobInsertion + JobChange metadata",
                    "Realistic performance metrics"
                ] if is_enhanced else [
                    "Basic log structure",
                    "Simple field generation"
                ]
            },
            "DATAPROC": {
                "name": "Dataproc",
                "description": "Google Cloud Dataproc cluster and job logs",
                "version": "v1 (Legacy)",
                "event_types": [
                    "JOB_SUBMIT",
                    "JOB_COMPLETE",
                    "CLUSTER_CREATE",
                    "CLUSTER_DELETE",
                    "SPARK_APPLICATION",
                    "YARN_APPLICATION"
                ],
                "supported": True
            },
            "PUBSUB": {
                "name": "Pub/Sub",
                "description": "Google Cloud Pub/Sub messaging logs",
                "event_types": [
                    "MESSAGE_PUBLISH",
                    "MESSAGE_PULL",
                    "SUBSCRIPTION_CREATE",
                    "TOPIC_CREATE"
                ],
                "supported": True
            },
            "CLOUD_FUNCTIONS": {
                "name": "Cloud Functions",
                "description": "Google Cloud Functions execution logs",
                "event_types": [
                    "FUNCTION_INVOCATION",
                    "FUNCTION_EXECUTION",
                    "FUNCTION_ERROR"
                ],
                "supported": True
            },
            "CLOUD_STORAGE": {
                "name": "Cloud Storage",
                "description": "Google Cloud Storage access logs",
                "event_types": [
                    "OBJECT_UPLOAD",
                    "OBJECT_DOWNLOAD",
                    "OBJECT_DELETE",
                    "BUCKET_OPERATION"
                ],
                "supported": True
            },
            "NETWORKING": {
                "name": "VPC Networking",
                "description": "Google Cloud VPC flow and firewall logs",
                "event_types": [
                    "VPC_FLOW",
                    "FIREWALL_RULE",
                    "LOAD_BALANCER"
                ],
                "supported": True
            }
        }

        return service_info.get(service_type, {})

    def health_check(self) -> Dict[str, Any]:
        """Perform health check on the service"""
        return {
            "status": "healthy",
            "service": "GCP Log Generator",
            "timestamp": datetime.now().isoformat(),
            "supported_services": self.get_supported_services(),
            "output_directory": settings.output_directory,
            "service_versions": self._get_all_service_versions()
        }

    def _get_all_service_versions(self) -> Dict[str, str]:
        versions = {}
        versions["BIGQUERY"] = "v2 (Enhanced)"
        versions["DATAPROC"] = "v2 (Enhanced)"
        versions["CLOUD_STORAGE"] = "v2 (Enhanced)"
        versions["PUBSUB"] = "v2 (Enhanced)"
        versions["CLOUD_FUNCTIONS"] = "v2 (Enhanced)"
        versions["NETWORKING"] = "v2 (Enhanced)"
        return versions
