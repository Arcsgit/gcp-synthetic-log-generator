"""Conversion service for calling Rust conversion microservice"""

import httpx
import logging
from pathlib import Path
from typing import Optional

from app.core.config import settings
from app.dto.conversion_response import ConversionResult

logger = logging.getLogger(__name__)


class ConversionService:
    """Service for calling Rust conversion microservice"""

    def __init__(self):
        self.rust_url = settings.rust_service_url
        self.rust_enabled = settings.rust_service_enabled
        self.timeout = httpx.Timeout(
            timeout=settings.rust_service_timeout if hasattr(settings, 'rust_service_timeout') else 300.0
        )  # Default 5 minutes for large files

        if self.rust_enabled:
            logger.info(f"✅ Rust conversion service enabled: {self.rust_url}")
        else:
            logger.warning("⚠️ Rust conversion service is disabled")

    async def convert_to_csv(
            self,
            file_path: str,
            array_path: str = "logs",
            return_file: bool = False
    ) -> ConversionResult:
        """
        Convert JSON to CSV via Rust service.

        Args:
            file_path: Path to JSON file to convert
            array_path: Path to array in JSON (e.g., 'logs', 'data.events')
            return_file: If True, return file content; if False, save to disk

        Returns:
            ConversionResult with conversion details
        """
        if not self.rust_enabled:
            logger.warning("Rust service is disabled - skipping CSV conversion")
            return ConversionResult(
                success=False,
                error_message="Rust conversion service is disabled"
            )

        logger.info(
            f"🔄 Converting to CSV - File: {file_path}, "
            f"Array path: {array_path}, Return file: {return_file}"
        )

        try:
            # Validate file exists
            if not Path(file_path).exists():
                raise FileNotFoundError(f"File not found: {file_path}")

            async with httpx.AsyncClient(timeout=self.timeout) as client:
                with open(file_path, "rb") as f:
                    files = {"file": (Path(file_path).name, f, "application/json")}
                    data = {
                        "arraypath": array_path,
                        "returnfile": str(return_file).lower()
                    }

                    logger.debug(f"Sending request to {self.rust_url}/convert/json-to-csv")

                    response = await client.post(
                        f"{self.rust_url}/convert/json-to-csv",
                        files=files,
                        data=data
                    )
                    response.raise_for_status()

                    if return_file:
                        # Return binary content
                        logger.info("✅ CSV conversion completed (file returned)")
                        return ConversionResult(
                            success=True,
                            format="CSV",
                            record_count=None,
                            duration_ms=None
                        )
                    else:
                        # Return JSON response
                        result = response.json()
                        logger.info(
                            f"✅ CSV conversion completed - "
                            f"Records: {result.get('recordcount')}, "
                            f"Output: {result.get('outputpath')}"
                        )
                        return ConversionResult(
                            success=True,
                            output_path=result.get("outputpath"),
                            record_count=result.get("recordcount"),
                            duration_ms=result.get("durationms"),
                            format="CSV"
                        )

        except FileNotFoundError as e:
            logger.error(f"❌ File not found: {str(e)}")
            return ConversionResult(
                success=False,
                error_message=str(e)
            )

        except httpx.HTTPStatusError as e:
            logger.error(f"❌ HTTP error during CSV conversion: {e.response.status_code} - {e.response.text}")
            return ConversionResult(
                success=False,
                error_message=f"HTTP {e.response.status_code}: {e.response.text}"
            )

        except httpx.TimeoutException:
            logger.error(f"❌ Timeout during CSV conversion (>{self.timeout.read}s)")
            return ConversionResult(
                success=False,
                error_message=f"Request timeout after {self.timeout.read} seconds"
            )

        except Exception as e:
            logger.error(f"❌ CSV conversion error: {str(e)}", exc_info=True)
            return ConversionResult(
                success=False,
                error_message=str(e)
            )

    async def convert_to_parquet(
            self,
            file_path: str,
            array_path: str = "logs",
            compression: str = "SNAPPY",
            return_file: bool = False
    ) -> ConversionResult:
        """
        Convert JSON to Parquet via Rust service.

        Args:
            file_path: Path to JSON file to convert
            array_path: Path to array in JSON (e.g., 'logs', 'data.events')
            compression: Compression type (SNAPPY, GZIP, ZSTD, LZ4, BROTLI, UNCOMPRESSED)
            return_file: If True, return file content; if False, save to disk

        Returns:
            ConversionResult with conversion details
        """
        if not self.rust_enabled:
            logger.warning("Rust service is disabled - skipping Parquet conversion")
            return ConversionResult(
                success=False,
                error_message="Rust conversion service is disabled"
            )

        logger.info(
            f"🔄 Converting to Parquet - File: {file_path}, "
            f"Compression: {compression}, Return file: {return_file}"
        )

        try:
            # Validate file exists
            if not Path(file_path).exists():
                raise FileNotFoundError(f"File not found: {file_path}")

            # Validate compression type
            valid_compressions = ["SNAPPY", "GZIP", "ZSTD", "LZ4", "BROTLI", "UNCOMPRESSED"]
            if compression.upper() not in valid_compressions:
                raise ValueError(
                    f"Invalid compression type: {compression}. "
                    f"Valid options: {', '.join(valid_compressions)}"
                )

            async with httpx.AsyncClient(timeout=self.timeout) as client:
                with open(file_path, "rb") as f:
                    files = {"file": (Path(file_path).name, f, "application/json")}
                    data = {
                        "arraypath": array_path,
                        "compression": compression.upper(),
                        "returnfile": str(return_file).lower()
                    }

                    logger.debug(f"Sending request to {self.rust_url}/convert/json-to-parquet")

                    response = await client.post(
                        f"{self.rust_url}/convert/json-to-parquet",
                        files=files,
                        data=data
                    )
                    response.raise_for_status()

                    if return_file:
                        logger.info(f"✅ Parquet conversion completed (file returned, {compression} compression)")
                        return ConversionResult(
                            success=True,
                            format="Parquet",
                            record_count=None,
                            duration_ms=None
                        )
                    else:
                        result = response.json()
                        logger.info(
                            f"✅ Parquet conversion completed - "
                            f"Records: {result.get('recordcount')}, "
                            f"Compression: {compression}, "
                            f"Output: {result.get('outputpath')}"
                        )
                        return ConversionResult(
                            success=True,
                            output_path=result.get("outputpath"),
                            record_count=result.get("recordcount"),
                            duration_ms=result.get("durationms"),
                            format=f"Parquet ({compression})"
                        )

        except FileNotFoundError as e:
            logger.error(f"❌ File not found: {str(e)}")
            return ConversionResult(
                success=False,
                error_message=str(e)
            )

        except ValueError as e:
            logger.error(f"❌ Validation error: {str(e)}")
            return ConversionResult(
                success=False,
                error_message=str(e)
            )

        except httpx.HTTPStatusError as e:
            logger.error(f"❌ HTTP error during Parquet conversion: {e.response.status_code} - {e.response.text}")
            return ConversionResult(
                success=False,
                error_message=f"HTTP {e.response.status_code}: {e.response.text}"
            )

        except httpx.TimeoutException:
            logger.error(f"❌ Timeout during Parquet conversion (>{self.timeout.read}s)")
            return ConversionResult(
                success=False,
                error_message=f"Request timeout after {self.timeout.read} seconds"
            )

        except Exception as e:
            logger.error(f"❌ Parquet conversion error: {str(e)}", exc_info=True)
            return ConversionResult(
                success=False,
                error_message=str(e)
            )

    async def health_check(self) -> bool:
        """
        Check if Rust conversion service is healthy.

        Returns:
            True if service is healthy, False otherwise
        """
        if not self.rust_enabled:
            return False

        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(5.0)) as client:
                response = await client.get(f"{self.rust_url}/health")
                response.raise_for_status()
                return True
        except Exception as e:
            logger.warning(f"Rust service health check failed: {str(e)}")
            return False
