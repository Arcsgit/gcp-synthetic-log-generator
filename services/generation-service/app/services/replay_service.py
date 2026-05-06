"""Replay service for replaying previously generated logs"""

import logging
from typing import List
from datetime import datetime, timedelta
from pathlib import Path

from app.models.common.log_entry import LogEntry
from app.dto.replay_request import ReplayRequest
from app.dto.replay_response import ReplayResponse
from app.utils.json_reader import JsonReader
from app.utils.json_writer import JsonWriter
from app.core.config import settings

logger = logging.getLogger(__name__)


class ReplayService:
    """Service for replaying logs with time compression"""

    def __init__(self):
        self.json_reader = JsonReader()
        self.json_writer = JsonWriter()
        self.output_directory = settings.output_directory

    def replay_logs(self, request: ReplayRequest) -> ReplayResponse:
        """
        Replay logs with time compression/expansion.

        Args:
            request: Replay request with input/output files and speed multiplier

        Returns:
            ReplayResponse with statistics
        """
        logger.info(f"🔄 Starting log replay - Speed: {request.speed_multiplier}x")

        # Construct full file paths
        input_path = self._get_file_path(request.input_file)
        output_path = self._get_file_path(request.output_file)

        # Validate input file exists
        if not input_path.exists():
            raise FileNotFoundError(f"Input file not found: {input_path}")

        # Read original logs
        logger.info(f"📖 Reading logs from {input_path}")
        original_logs = self.json_reader.read_from_file(str(input_path))

        if not original_logs:
            raise ValueError("No logs found in input file")

        # Sort by timestamp
        original_logs.sort(key=lambda log: log.timestamp)

        # Calculate original time span
        first_timestamp = original_logs[0].timestamp
        last_timestamp = original_logs[-1].timestamp
        original_span_seconds = (last_timestamp - first_timestamp).total_seconds()
        original_span_minutes = original_span_seconds / 60

        # Replay logs with adjusted timestamps
        replay_start = datetime.now()
        replayed_logs: List[LogEntry] = []

        logger.info(f"⚙️ Replaying {len(original_logs)} logs...")

        for i, original_log in enumerate(original_logs):
            # Calculate offset from first log
            offset_seconds = (original_log.timestamp - first_timestamp).total_seconds()

            # Adjust offset by speed multiplier
            adjusted_offset_seconds = offset_seconds / request.speed_multiplier

            # Calculate new timestamp
            new_timestamp = replay_start + timedelta(seconds=adjusted_offset_seconds)

            # Create replayed log entry with new timestamp
            replayed_log = LogEntry(
                timestamp=new_timestamp,
                receive_timestamp=new_timestamp + timedelta(milliseconds=50),
                log_name=original_log.log_name,
                severity=original_log.severity,
                insert_id=original_log.insert_id,
                resource=original_log.resource,
                trace=original_log.trace,
                span_id=original_log.span_id,
                labels=original_log.labels,
                proto_payload=original_log.proto_payload
            )

            replayed_logs.append(replayed_log)

            # Log progress
            if (i + 1) % 100 == 0:
                logger.debug(f"Replayed {i + 1}/{len(original_logs)} logs")

        # Calculate replayed time span
        replayed_span_seconds = original_span_seconds / request.speed_multiplier
        replayed_span_minutes = replayed_span_seconds / 60

        # Write replayed logs
        logger.info(f"💾 Writing replayed logs to {output_path}")
        self.json_writer.write_to_file(replayed_logs, str(output_path))

        logger.info("=" * 80)
        logger.info(f"✅ Successfully replayed {len(replayed_logs)} logs")
        logger.info(f"📊 Original time span: {original_span_minutes:.2f} minutes")
        logger.info(f"📊 Replayed time span: {replayed_span_minutes:.2f} minutes")
        logger.info(f"📄 Output: {output_path}")
        logger.info("=" * 80)

        return ReplayResponse(
            message="Successfully replayed logs",
            input_file=str(input_path),
            output_file=str(output_path),
            speed_multiplier=request.speed_multiplier,
            total_logs_replayed=len(replayed_logs),
            original_time_span_minutes=round(original_span_minutes, 2),
            replayed_time_span_minutes=round(replayed_span_minutes, 2),
            replayed_at=datetime.now(),
            execution_time_ms=0  # Will be set by controller
        )

    def _get_file_path(self, filename: str) -> Path:
        """Get full file path, handling relative paths"""
        path = Path(filename)

        # If absolute path, return as-is
        if path.is_absolute():
            return path

        # If relative path, prepend output directory
        return Path(self.output_directory) / path
