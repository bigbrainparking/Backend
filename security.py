"""JWT 발급·검사와 역할(role) 확인.

비밀번호 확인·5회 실패 잠금·로그인 기록은 DB 함수 api_login 이 한다.
백엔드는 로그인 성공 후 토큰을 만들고, 🔒 API 마다 토큰에서 user_id·role 을 꺼내 확인한다.
"""

from datetime import datetime, timedelta, timezone
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from config import jwt_settings
from schemas.auth import CurrentUser

_bearer = HTTPBearer(auto_error=False, description="로그인 응답의 access_token 을 붙여 넣으세요.")

UNAUTHORIZED = "로그인이 필요합니다."
FORBIDDEN = "권한이 없습니다."


def create_access_token(user: CurrentUser) -> tuple[str, int]:
    """(토큰, 유효 시간(초)) 를 돌려준다."""
    settings = jwt_settings()
    expires_in = int(settings["expire_minutes"]) * 60
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user.user_id),
        "login_id": user.login_id,
        "name": user.name,
        "role": user.role,
        "org_id": user.org_id,
        "iat": now,
        "exp": now + timedelta(seconds=expires_in),
    }
    token = jwt.encode(payload, str(settings["secret"]), algorithm=str(settings["algorithm"]))
    return token, expires_in


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> CurrentUser:
    """Authorization: Bearer <토큰> 을 확인한다. 없거나 틀리거나 만료면 401."""
    if credentials is None:
        raise HTTPException(401, UNAUTHORIZED, headers={"WWW-Authenticate": "Bearer"})
    settings = jwt_settings()
    try:
        payload = jwt.decode(
            credentials.credentials,
            str(settings["secret"]),
            algorithms=[str(settings["algorithm"])],
            options={"require": ["exp", "sub"]},
        )
        return CurrentUser(
            user_id=int(payload["sub"]),
            login_id=payload["login_id"],
            name=payload.get("name"),
            role=payload["role"],
            org_id=payload.get("org_id"),
        )
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise HTTPException(401, "토큰이 올바르지 않거나 만료되었습니다. 다시 로그인하세요.",
                            headers={"WWW-Authenticate": "Bearer"})


def require_roles(*roles: str):
    """지정한 role 만 통과. 예: Depends(require_roles("admin"))"""

    def checker(user: Annotated[CurrentUser, Depends(get_current_user)]) -> CurrentUser:
        if user.role not in roles:
            raise HTTPException(403, FORBIDDEN)
        return user

    return checker


def get_client_ip(request: Request) -> str | None:
    """부른 쪽 주소. 관리자 화면(Streamlit)은 서버에서 부르므로 사용자 PC 가 아니라 화면 서버 주소가 나온다."""
    return request.client.host if request.client else None


# 라우터에서 쓰기 편한 이름
ClientIp = Annotated[str | None, Depends(get_client_ip)]
LoginRequired = Annotated[CurrentUser, Depends(get_current_user)]
AdminOnly = Annotated[CurrentUser, Depends(require_roles("admin"))]
