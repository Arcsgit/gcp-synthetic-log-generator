from enum import Enum


class TimestampPattern(str, Enum):
    """
    Timestamp generation patterns for realistic log timing.
    """

    # Even distribution over time range
    STEADY_STREAM = "STEADY_STREAM"

    # 30% recent, 70% spread out (simulates batch processing)
    BURST_LOAD = "BURST_LOAD"

    # 80% during business hours (9am-5pm), 20% off-hours
    BUSINESS_HOURS = "BUSINESS_HOURS"

    # Completely random uniform distribution
    RANDOM = "RANDOM"

    # Peak during specific hours (e.g., 2pm-4pm)
    PEAK_HOURS = "PEAK_HOURS"

    # Gradual increase over time
    RAMP_UP = "RAMP_UP"

    # Gradual decrease over time
    RAMP_DOWN = "RAMP_DOWN"

    def get_description(self) -> str:
        """Get human-readable description"""
        descriptions = {
            "STEADY_STREAM": "Even distribution over time range",
            "BURST_LOAD": "30% recent, 70% spread out",
            "BUSINESS_HOURS": "80% during 9am-5pm, 20% off-hours",
            "RANDOM": "Completely random uniform distribution",
            "PEAK_HOURS": "Peak activity during 2pm-4pm",
            "RAMP_UP": "Gradual increase over time",
            "RAMP_DOWN": "Gradual decrease over time",
        }
        return descriptions.get(self.value, "Unknown pattern")
