from database import fetch_one
from schemas.auth import LoginResult


def login(login_id: str, password: str, client_ip: str | None) -> LoginResult:
    """api_login 은 항상 1행을 돌려준다. 비밀번호는 로그에 남기지 않는다."""
    row = fetch_one("SELECT * FROM api_login(%s, %s, %s)", (login_id, password, client_ip))
    return LoginResult.model_validate(row)


def change_password(user_id: int, old_password: str, new_password: str) -> bool:
    """지금 비밀번호가 맞으면 True."""
    row = fetch_one("SELECT api_user_change_password(%s, %s, %s) AS ok", (user_id, old_password, new_password))
    return bool(row and row["ok"])
