from typing import Any

from database import fetch_all, fetch_one
from schemas.admin import LoginLog, Notification, Org, User

# 계정을 바꾸는 관리자 (user_id, ip). DB 가 audit_log 에 누가 바꿨는지 남길 때 쓴다
Actor = tuple[int, str | None]


# ---------- ⑭ 계정 ----------
def list_users() -> list[User]:
    return [User.model_validate(r) for r in fetch_all("SELECT * FROM api_user_list()")]


def create_user(login_id: str, temp_password: str, name: str, role: str, org_id: int | None,
                email: str | None, phone: str | None, actor: Actor) -> int:
    row = fetch_one("SELECT api_user_create(%s, %s, %s, %s, %s, %s, %s) AS user_id",
                    (login_id, temp_password, name, role, org_id, email, phone), actor=actor)
    return row["user_id"]


_UPDATABLE = ("name", "role", "org_id", "is_active", "email", "phone")


def update_user(user_id: int, changes: dict[str, Any], actor: Actor) -> bool:
    """보낸 항목만 이름 붙여 넘긴다 (p_role => ...). 칸 이름은 위 목록에 있는 것만 허용."""
    given = {k: v for k, v in changes.items() if k in _UPDATABLE}
    args = ", ".join(["%s"] + [f"p_{k} => %s" for k in given])
    row = fetch_one(f"SELECT api_user_update({args}) AS ok", (user_id, *given.values()), actor=actor)
    return bool(row and row["ok"])


def reset_password(user_id: int, temp_password: str, actor: Actor) -> bool:
    row = fetch_one("SELECT api_user_reset_password(%s, %s) AS ok", (user_id, temp_password), actor=actor)
    return bool(row and row["ok"])


# ---------- ⑭-2 ----------
def list_orgs() -> list[Org]:
    return [Org.model_validate(r) for r in fetch_all("SELECT * FROM api_org_list()")]


def create_org(name: str, district: str | None) -> int:
    return fetch_one("SELECT api_org_create(%s, %s) AS org_id", (name, district))["org_id"]


def list_login_logs(user_id: int | None, limit: int) -> list[LoginLog]:
    return [LoginLog.model_validate(r) for r in fetch_all("SELECT * FROM api_login_log(%s, %s)", (user_id, limit))]


# ---------- ⑮ 알림 ----------
def unread_count() -> int:
    return fetch_one("SELECT api_notification_unread_count() AS n")["n"]


def list_notifications(unread_only: bool, limit: int, offset: int) -> list[Notification]:
    rows = fetch_all("SELECT * FROM api_notification_list(%s, %s, %s)", (unread_only, limit, offset))
    return [Notification.model_validate(r) for r in rows]


def mark_read(notification_id: int | None, user_id: int) -> int:
    """notification_id 가 None 이면 전부 읽음. 바뀐 개수."""
    return fetch_one("SELECT api_notification_read(%s, %s) AS n", (notification_id, user_id))["n"]
