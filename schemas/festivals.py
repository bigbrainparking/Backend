from datetime import date

from pydantic import BaseModel


class Festival(BaseModel):
    festival_id: int
    name: str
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
