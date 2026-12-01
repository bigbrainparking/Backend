from datetime import datetime

from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI(title="BigBrain Parking API")


class HourlyMetric(BaseModel):
    device_id: str
    hour_start: datetime
    actual_utilization_rate: float = Field(ge=0, le=100, description="Percentage (0–100)")


@app.get("/api/v1/stats/hourly-matrix", response_model=list[HourlyMetric])
def get_hourly_matrix() -> list[HourlyMetric]:
    return [
        HourlyMetric(
            device_id="PARK-001",
            hour_start=datetime.fromisoformat("2026-12-01T09:00:00+09:00"),
            actual_utilization_rate=15.2,
        ),
        HourlyMetric(
            device_id="PARK-001",
            hour_start=datetime.fromisoformat("2026-12-01T10:00:00+09:00"),
            actual_utilization_rate=42.8,
        ),
        HourlyMetric(
            device_id="PARK-002",
            hour_start=datetime.fromisoformat("2026-12-01T10:00:00+09:00"),
            actual_utilization_rate=68.5,
        ),
    ]
