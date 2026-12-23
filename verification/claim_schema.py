
from typing import Literal, Optional
from pydantic import BaseModel, Field


MetricName = Literal[
    "mean_glucose",
    "median_glucose",
    "std_deviation",
    "minimum",
    "maximum",
    "time_in_range_pct",
    "below_range_pct",
    "above_range_pct",
    "total_readings"
]


class InsightClaim(BaseModel):
    claim_id: str

    metric: MetricName

    claimed_value: float

    unit: str

    # ISO datetime strings.
    # The end of the window is exclusive.
    window_start: Optional[str] = None
    window_end: Optional[str] = None

    # Optional comparison against a reference value.
    comparison: Optional[
        Literal["below", "above", "equal"]
    ] = None

    reference_value: Optional[float] = None

    interpretation: str

    @property
    def has_time_window(self):
        return (
            self.window_start is not None
            and self.window_end is not None
        )
