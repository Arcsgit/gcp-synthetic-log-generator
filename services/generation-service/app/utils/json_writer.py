"""JSON writer utility for log entries"""

import json
import logging
from typing import List
from pathlib import Path

from app.models.common.log_entry import LogEntry

logger = logging.getLogger(__name__)


class JsonWriter:
    """Handles JSON serialization and writing of log entries"""

    def write_to_file(self, log_entries: List[LogEntry], output_file: str) -> None:
        """
        Write log entries to JSON file with 'logs' array wrapper

        Args:
            log_entries: List of LogEntry objects to write
            output_file: Output file path
        """
        logger.info(f"📝 Writing {len(log_entries)} logs to {output_file}")

        # Ensure parent directory exists
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Convert entries to dict format
        logs_data = []
        for entry in log_entries:
            entry_dict = entry.model_dump(exclude_none=True, mode='json')
            logs_data.append(entry_dict)

        # Wrap in logs array
        output_data = {"logs": logs_data}

        # Write to file with pretty formatting
        with open(output_file, mode='w', encoding='utf-8') as f:
            json_str = json.dumps(output_data, indent=2, default=str)
            # Replace escaped forward slashes
            json_str = json_str.replace(r'\/', '/')
            f.write(json_str)

        logger.info(f"✅ Successfully wrote {len(log_entries)} logs to {output_file}")

        # Verify file was created
        if output_path.exists():
            file_size = output_path.stat().st_size
            logger.info(f"📊 File size: {file_size:,} bytes")
        else:
            logger.error(f"❌ File was not created: {output_file}")

    def read_from_file(self, input_file: str) -> List[LogEntry]:
        """
        Read log entries from JSON file (expects 'logs' array wrapper)

        Args:
            input_file: Input file path

        Returns:
            List of LogEntry objects
        """
        logger.info(f"📖 Reading logs from {input_file}")

        with open(input_file, mode='r', encoding='utf-8') as f:
            content = f.read()

        data = json.loads(content)

        # Extract logs array
        logs_array = data.get("logs", [])

        entries = []
        for log_data in logs_array:
            entry = LogEntry(**log_data)
            entries.append(entry)

        logger.info(f"✅ Successfully read {len(entries)} logs from {input_file}")
        return entries

    def to_json(self, log_entry: LogEntry) -> str:
        """
        Convert single log entry to JSON string

        Args:
            log_entry: LogEntry object

        Returns:
            JSON string representation
        """
        json_str = log_entry.model_dump_json(exclude_none=True, indent=2)
        return json_str.replace(r'\/', '/')
