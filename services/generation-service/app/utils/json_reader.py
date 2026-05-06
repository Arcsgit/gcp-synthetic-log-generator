"""JSON reader utility"""

import json
import logging
from typing import List
from pathlib import Path

from app.models.common.log_entry import LogEntry

logger = logging.getLogger(__name__)


class JsonReader:
    """Utility for reading log entries from JSON files"""

    def read_from_file(self, filepath: str) -> List[LogEntry]:
        """
        Read log entries from JSON file.

        Args:
            filepath: Path to JSON file

        Returns:
            List of LogEntry objects
        """
        logger.info(f"Reading logs from {filepath}")

        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # Handle both wrapped format {"logs": [...]} and direct array format
        if isinstance(data, dict) and 'logs' in data:
            logs_data = data['logs']
        elif isinstance(data, list):
            logs_data = data
        else:
            raise ValueError("Invalid JSON format: expected array or object with 'logs' key")

        # Convert to LogEntry objects
        logs = []
        for log_dict in logs_data:
            log_entry = LogEntry(**log_dict)
            logs.append(log_entry)

        logger.info(f"Successfully read {len(logs)} logs from {filepath}")
        return logs
