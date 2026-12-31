"""FastAPI 入口：启动时检查结构版本，挂载 CORS 与全部路由。

本地启动：
    cd backend
    pip install -r requirements.txt
    python -B scripts/migrate_db.py --apply
    uvicorn app.main:app
"""
import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from . import repos
from .auth import require_session, router as auth_router
from .config import settings
from .database import close_pool, init_db, init_pool
from .goal_repo import GoalError
from .routers import (
    completions,
    goals,
    logs,
    profile,
    stages,
    steps,
    suggestions,
    summary,
    todos,
)

logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        init_pool()
        init_db()
        yield
    finally:
        close_pool()


app = FastAPI(title="自我驱动系统 API", version="0.1.0", lifespan=lifespan,
              dependencies=[Depends(require_session)], docs_url=None, redoc_url=None, openapi_url=None)

# 开发期允许前端 dev server 跨域；部署时由 Nginx 同源反代，可移除
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(profile.router)
app.include_router(stages.router)
app.include_router(suggestions.router)
app.include_router(todos.router)
app.include_router(steps.router)
app.include_router(completions.router)
app.include_router(summary.router)
app.include_router(logs.router)
app.include_router(goals.router)


@app.exception_handler(GoalError)
async def goal_error_handler(request, error: GoalError):
    return JSONResponse(status_code=error.status_code, content={"detail": error.detail})


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request, error: RequestValidationError):
    if request.url.path == "/api/goals" or request.url.path.startswith("/api/goals/"):
        detail = "; ".join(
            f"{'.'.join(str(part) for part in item['loc'])}: {item['msg']}"
            for item in error.errors()
        )
        return JSONResponse(status_code=422, content={"detail": detail})
    return await request_validation_exception_handler(request, error)


@app.get("/api/health")
def health():
    return {"ok": True, "ai_configured": settings.ai_configured, "model": settings.deepseek_model}
