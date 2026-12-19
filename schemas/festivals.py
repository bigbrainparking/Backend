from datetime import date

from pydantic import BaseModel, Field


class Festival(BaseModel):
    festival_id: int
    name: str
    short_name: str | None = Field(description="약칭 (카드·차트처럼 좁은 곳에 쓰는 짧은 이름)")
    venue: str | None
    district: str | None
    start_date: date
    end_date: date
    status: str
    d_day: int
    lat: float | None
    lon: float | None
    lots_1km: int
    disabled_spaces_1km: int
    has_data: bool
