"""
Base data generator with common utilities.

Provides shared functionality for all data generators.
"""

import random
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from pathlib import Path


class BaseDataGenerator:
    """
    Abstract base class for data generators.

    Provides common utilities for generating realistic data.
    """

    def __init__(self, seed: Optional[int] = None):
        """
        Initialize generator.

        Args:
            seed: Random seed for reproducibility
        """
        if seed is not None:
            random.seed(seed)

        self.data_dir = Path(__file__).parent.parent / "datasets"

    def load_text_file(self, filename: str) -> List[str]:
        """
        Load lines from a text file.

        Args:
            filename: Name of file in datasets directory

        Returns:
            List of lines (stripped, non-empty)
        """
        file_path = self.data_dir / filename

        if not file_path.exists():
            return []

        with open(file_path, 'r', encoding='utf-8') as f:
            return [line.strip() for line in f if line.strip()]

    def load_json_file(self, filename: str) -> Dict[str, Any]:
        """
        Load data from a JSON file.

        Args:
            filename: Name of JSON file in datasets directory

        Returns:
            Parsed JSON data
        """
        import json

        file_path = self.data_dir / filename

        if not file_path.exists():
            return {}

        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)

    def random_choice(self, items: List[Any]) -> Any:
        """Get random item from list"""
        return random.choice(items) if items else None

    def random_weighted_choice(self, items: List[Any], weights: List[float]) -> Any:
        """Get random item with weighted probability"""
        return random.choices(items, weights=weights, k=1)[0] if items else None

    def random_int(self, min_val: int, max_val: int) -> int:
        """Generate random integer in range"""
        return random.randint(min_val, max_val)

    def random_float(self, min_val: float, max_val: float, decimals: int = 2) -> float:
        """Generate random float in range"""
        return round(random.uniform(min_val, max_val), decimals)

    def random_bool(self, probability: float = 0.5) -> bool:
        """Generate random boolean with given probability of True"""
        return random.random() < probability

    def random_timestamp(
            self,
            base_time: datetime,
            max_offset_seconds: int = 3600
    ) -> datetime:
        """Generate random timestamp near base time"""
        offset = random.randint(-max_offset_seconds, max_offset_seconds)
        return base_time + timedelta(seconds=offset)

    def generate_id(self, prefix: str = "", length: int = 16) -> str:
        """Generate random ID"""
        import uuid
        id_part = uuid.uuid4().hex[:length]
        return f"{prefix}{id_part}" if prefix else id_part
