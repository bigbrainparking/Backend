import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
import psycopg

from routers import auth, dashboard, dummy, festivals, health

logger = logging.getLogger("uvicorn.error")

app = FastAPI(title="BigBrain Parking API")
app.include_router(dummy.router)
app.include_router(health.router)
app.include_router(auth.router)
app.include_router(festivals.router)
app.include_router(dashboard.router)


@app.exception_handler(psycopg.OperationalError)
async def database_unavailable(request: Request, exc: psycopg.OperationalError) -> JSONResponse:
    logger.error("DB 연결 실패 %s: %s", request.url.path, exc)
    return JSONResponse(status_code=503, content={"detail": "데이터베이스에 연결할 수 없습니다."})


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
