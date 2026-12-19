from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
import psycopg

from routers import dashboard, dummy, festivals, health

app = FastAPI(title="BigBrain Parking API")
app.include_router(dummy.router)
app.include_router(health.router)
app.include_router(festivals.router)
app.include_router(dashboard.router)


@app.exception_handler(psycopg.OperationalError)
async def database_unavailable(request: Request, exc: psycopg.OperationalError) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": "데이터베이스에 연결할 수 없습니다."})


@app.exception_handler(psycopg.Error)
async def database_error(request: Request, exc: psycopg.Error) -> JSONResponse:
    return JSONResponse(status_code=500, content={"detail": "데이터베이스 조회 중 오류가 발생했습니다."})
