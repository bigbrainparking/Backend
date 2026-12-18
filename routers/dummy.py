from datetime import datetime

from fastapi import APIRouter

from schemas.dummy import HourlyMetric

router = APIRouter(tags=["테스트용 더미 API"])


@router.get(
    "/api/v1/stats/hourly-matrix",
    response_model=list[HourlyMetric],
    summary="시간대별 주차 이용률 (테스트용 더미 데이터)",
    description="DB 조회 없이 고정된 테스트 데이터를 반환합니다. 기존 응답 형식을 유지합니다.",
)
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
