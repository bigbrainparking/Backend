import psycopg
from fastapi import APIRouter, HTTPException, Request

from schemas.auth import CurrentUser, LoginRequest, LoginResponse, LoginUser, PasswordChangeRequest
from security import LoginRequired, create_access_token
from services import auth as auth_service

router = APIRouter(tags=["로그인"])

WRONG_CREDENTIALS = "아이디 또는 비밀번호가 틀립니다."


@router.post(
    "/api/auth/login",
    response_model=LoginResponse,
    summary="⑬ 로그인",
    description=(
        "DB 함수 api_login 으로 아이디·비밀번호를 확인하고 JWT 를 발급합니다. "
        "받은 access_token 을 이후 🔒 API 에 `Authorization: Bearer <토큰>` 헤더로 붙이세요. "
        "user.must_change_password 가 true 면 비밀번호 변경 화면으로 보내 주세요. "
        "5번 연속 틀리면 10분 잠깁니다."
    ),
    responses={
        401: {"description": "아이디 또는 비밀번호 틀림"},
        403: {"description": "비활성화된 계정"},
        423: {"description": "5회 실패로 잠김 (detail 에 풀리는 시각)"},
    },
)
def login(body: LoginRequest, request: Request) -> LoginResponse:
    client_ip = request.client.host if request.client else None
    result = auth_service.login(body.login_id, body.password, client_ip)

    if result.result == "ok":
        user = LoginUser(
            user_id=result.user_id,
            login_id=result.login_id,
            name=result.name,
            role=result.role,
            org_id=result.org_id,
            org_name=result.org_name,
            must_change_password=bool(result.must_change_password),
        )
        token, expires_in = create_access_token(user)
        return LoginResponse(access_token=token, expires_in=expires_in, user=user)
    if result.result == "inactive":
        raise HTTPException(403, "비활성화된 계정입니다. 관리자에게 문의하세요.")
    if result.result == "locked" or (result.result == "wrong_password" and result.locked_until):
        until = result.locked_until.isoformat() if result.locked_until else None
        raise HTTPException(423, {"message": "비밀번호를 5번 틀려 잠겼습니다. 잠시 후 다시 시도하세요.",
                                  "locked_until": until})
    # wrong_password 와 no_user 는 구분하지 않고 같은 메시지 (API.md 규칙)
    raise HTTPException(401, WRONG_CREDENTIALS)


@router.get(
    "/api/auth/me",
    response_model=CurrentUser,
    summary="⑬ 내 정보 (토큰 확인)",
    description="토큰이 살아 있는지, 누구로 로그인했는지 확인합니다.",
    responses={401: {"description": "토큰 없음·틀림·만료"}},
)
def me(user: LoginRequired) -> CurrentUser:
    return user


@router.post(
    "/api/auth/password",
    summary="⑬-2 비밀번호 변경 🔒",
    description="DB 함수 api_user_change_password. 새 비밀번호는 8자 이상. 성공하면 다시 로그인할 필요는 없습니다.",
    responses={400: {"description": "지금 비밀번호 틀림 / 새 비밀번호 규칙 위반"}, 401: {"description": "로그인 필요"}},
)
def change_password(body: PasswordChangeRequest, user: LoginRequired) -> dict[str, str]:
    try:
        ok = auth_service.change_password(user.user_id, body.old_password, body.new_password)
    except psycopg.errors.InvalidParameterValue:  # SQLSTATE 22023: 8자 미만
        raise HTTPException(400, "새 비밀번호는 8자 이상이어야 합니다.")
    if not ok:
        raise HTTPException(400, "지금 비밀번호가 틀립니다.")
    return {"status": "ok"}
