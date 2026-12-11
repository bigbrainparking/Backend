from datetime import datetime

from pydantic import BaseModel, Field


class HourlyMetric(BaseModel):
    device_id: str
    hour_start: datetime
    actual_utilization_rate: float = Field(ge=0, le=100, description="Percentage (0–100)")
