import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
import psycopg

from routers import admin, auth, dashboard, dummy, festival_ops, festivals, health, prep, stats, violations

logger = logging.getLogger("uvicorn.error")

app = FastAPI(title="BigBrain Parking API")
from routers import public  # noqa: E402  대민용(로그인 없음): ⑫ 주변 주차장 + /public 페이지

app.include_router(public.router)
public.mount_public(app)

app.include_router(dummy.router)
app.include_router(health.router)
app.include_router(auth.router)
app.include_router(festivals.router)
app.include_router(dashboard.router)
app.include_router(violations.router)
app.include_router(festival_ops.router)
app.include_router(prep.router)
app.include_router(stats.router)
app.include_router(admin.router)


@app.exception_handler(psycopg.OperationalError)
async def database_unavailable(request: Request, exc: psycopg.OperationalError) -> JSONResponse:
    logger.error("DB 연결 실패 %s: %s", request.url.path, exc)
    return JSONResponse(status_code=503, content={"detail": "데이터베이스에 연결할 수 없습니다."})


# DB 가 거절한 이유별 HTTP 코드 (DB 레포 docs/INTEGRATION.md 1-6)
_DB_REJECTIONS = {
    psycopg.errors.InsufficientPrivilege: (403, "권한이 없습니다."),          # 42501 조회 전용 계정 등
    psycopg.errors.InvalidParameterValue: (400, "입력값이 올바르지 않습니다."),  # 22023
    psycopg.errors.CheckViolation: (400, "허용되지 않는 값입니다."),            # 23514
    psycopg.errors.ForeignKeyViolation: (400, "없는 번호를 참조합니다."),        # 23503
    psycopg.errors.UniqueViolation: (409, "이미 있는 값입니다."),               # 23505
}


async def database_rejected(request: Request, exc: psycopg.Error) -> JSONResponse:
    status, message = _DB_REJECTIONS[type(exc)]
    logger.warning("DB 거절 %s: %s: %s", request.url.path, type(exc).__name__, exc)
    return JSONResponse(status_code=status, content={"detail": message})


for _error in _DB_REJECTIONS:
    app.add_exception_handler(_error, database_rejected)


@app.exception_handler(psycopg.Error)
async def database_error(request: Request, exc: psycopg.Error) -> JSONResponse:
    # 응답에는 숨기고, 원인은 서버 터미널(docker logs)에만 남긴다
    logger.error("DB 조회 오류 %s: %s: %s", request.url.path, type(exc).__name__, exc)
    return JSONResponse(status_code=500, content={"detail": "데이터베이스 조회 중 오류가 발생했습니다."})


@app.exception_handler(RuntimeError)
async def server_misconfigured(request: Request, exc: RuntimeError) -> JSONResponse:
    # 예: .env 에 JWT_SECRET 이 없음
    logger.error("서버 설정 오류 %s: %s", request.url.path, exc)
    return JSONResponse(status_code=500, content={"detail": "서버 설정 오류입니다. 서버 로그를 확인하세요."})


# ── AI 증거 사진·영상 + 대민 모바일 페이지 CORS ─────────────────────────
# (다른 라우터와 충돌을 줄이려고 맨 아래에 따로 둠)
import os  # noqa: E402

from fastapi.middleware.cors import CORSMiddleware  # noqa: E402

from routers import media  # noqa: E402

app.include_router(media.router)

# 대민 모바일 페이지(bigbrainparking/Mobile-Frontend)가 브라우저에서 직접
# 로그인 없는 GET API(① 축제 목록, ③ 지도, ⑫ 주변 주차장)를 부른다.
# 관리자 화면(Streamlit)은 서버에서 부르므로 CORS 와 상관없다.
# 시연은 "*". 배포 주소가 정해지면 .env 에 CORS_ORIGINS=https://a.com,https://b.com 처럼 적기
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in os.getenv("CORS_ORIGINS", "*").split(",") if o.strip()],
    allow_methods=["GET"],
    allow_headers=["*"],
)
