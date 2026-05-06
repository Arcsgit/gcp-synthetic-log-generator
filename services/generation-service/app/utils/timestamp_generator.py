from datetime import datetime, timedelta
import random
from app.models.enums.timestamp_pattern import TimestampPattern


class TimestampGenerator:
    """Generates realistic timestamps based on different patterns"""

    def __init__(self, pattern: TimestampPattern, time_range_minutes: int):
        self.pattern = pattern
        self.time_range_minutes = time_range_minutes
        self.base_time = datetime.now()

    def generate(self) -> datetime:
        """Generate timestamp based on configured pattern"""
        if self.pattern == TimestampPattern.STEADY_STREAM:
            return self._steady_stream()
        elif self.pattern == TimestampPattern.BURST_LOAD:
            return self._burst_load()
        elif self.pattern == TimestampPattern.BUSINESS_HOURS:
            return self._business_hours()
        else:  # RANDOM
            return self._random_pattern()

    def _steady_stream(self) -> datetime:
        """Even distribution over time range"""
        offset_minutes = random.uniform(0, self.time_range_minutes)
        return self.base_time - timedelta(minutes=offset_minutes)

    def _burst_load(self) -> datetime:
        """Clusters of activity - 70% recent, 30% spread out"""
        if random.random() < 0.7:
            # 70% within recent 20% of time range
            offset_minutes = random.uniform(0, self.time_range_minutes * 0.2)
        else:
            # 30% spread across full range
            offset_minutes = random.uniform(0, self.time_range_minutes)

        return self.base_time - timedelta(minutes=offset_minutes)

    def _business_hours(self) -> datetime:
        """80% during business hours (9am-5pm), 20% off-hours"""
        offset_minutes = random.uniform(0, self.time_range_minutes)
        timestamp = self.base_time - timedelta(minutes=offset_minutes)

        # Adjust to business hours pattern
        hour = timestamp.hour

        # 80% chance to be during business hours
        if random.random() < 0.8:
            # Business hours: 9-17 (9am-5pm)
            if hour < 9 or hour >= 17:
                # Shift to business hours
                business_hour = random.randint(9, 16)
                timestamp = timestamp.replace(hour=business_hour)

        return timestamp

    def _random_pattern(self) -> datetime:
        """Completely random distribution"""
        offset_minutes = random.uniform(0, self.time_range_minutes)
        return self.base_time - timedelta(minutes=offset_minutes)
