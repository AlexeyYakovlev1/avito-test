from contextlib import asynccontextmanager

from arq import create_pool
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from config import settings
from controllers.auth_controller import router as auth_router
from controllers.booking_controller import router as booking_router
from controllers.room_controller import router as room_router
from controllers.schedule_controller import router as schedule_router
from controllers.slot_controller import router as slot_router
from entities.base_entity import Base
from exception import AppException, error_response
from lib.db_lib import engine
from worker.worker_settings import WorkerSettings


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all) # при запуске создаем все сущности
    app.state.redis_pool = await create_pool(WorkerSettings.redis_settings)
    yield
    await app.state.redis_pool.close()

app = FastAPI(lifespan=lifespan, title=settings.APP_TITLE, description=settings.APP_DESCRIPTION, version=settings.APP_API_VERSION)

# всегда 200 (health cehck)
@app.get("/_info")
def read_root():
    return { "status": "ok" }

app.include_router(auth_router)
app.include_router(room_router)
app.include_router(schedule_router)
app.include_router(slot_router)
app.include_router(booking_router)

# Кастомные AppException
@app.exception_handler(AppException)
async def app_exception_handler(_: Request, exc: AppException):
    return JSONResponse(
        status_code=exc.status_code,
        content=error_response(exc.code, exc.message)
    )

# Pydantic валидация
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=400,
        content=error_response("INVALID_REQUEST", "invalid request")
    )

# 401 от HTTPException
@app.exception_handler(HTTPException)
async def http_exception_handler(_: Request, exc: HTTPException):
    code_map = {
        401: "UNAUTHORIZED",
        403: "FORBIDDEN",
        404: "NOT_FOUND",
        409: "CONFLICT"
    }
    code = code_map.get(exc.status_code, "INTERNAL_ERROR")
    return JSONResponse(
        status_code=exc.status_code,
        content=error_response(code, exc.detail if isinstance(exc.detail, str) else "error")
    )

# Все остальные необработанные
@app.exception_handler(Exception)
async def unhandled_exception_handler(_: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content=error_response("INTERNAL_ERROR", "internal server error")
    )
