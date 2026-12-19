from datetime import datetime

from database import fetch_all, fetch_one
from schemas.prep import ChecklistItem, ChecklistResult, Device, PastCount


def get_checklist(festival_id: int) -> list[ChecklistItem]:
    return [ChecklistItem.model_validate(r) for r in fetch_all("SELECT * FROM api_festival_checklist(%s)", (festival_id,))]


def set_checklist(festival_id: int, item_no: int, checked: bool, user_id: int) -> ChecklistResult | None:
    row = fetch_one("SELECT * FROM api_festival_checklist_set(%s, %s, %s, %s)",
                    (festival_id, item_no, checked, user_id))
    return ChecklistResult.model_validate(row) if row else None


def get_past_counts(festival_id: int, radius: int) -> list[PastCount]:
    rows = fetch_all("SELECT * FROM api_festival_past_counts(%s, %s)", (festival_id, radius))
    return [PastCount.model_validate(r) for r in rows]


_DEVICE_SQL = "SELECT * FROM api_device_list(%s, COALESCE(%s::timestamptz, now()), %s, %s)"


def list_devices(festival_id: int | None, at: datetime | None, radius: int) -> list[Device]:
    return [Device.model_validate(r) for r in fetch_all(_DEVICE_SQL, (festival_id, at, radius, None))]


def get_device(device_id: str, at: datetime | None) -> Device | None:
    row = fetch_one(_DEVICE_SQL, (None, at, 500, device_id))
    return Device.model_validate(row) if row else None
