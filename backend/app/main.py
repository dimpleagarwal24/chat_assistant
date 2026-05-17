"""FastAPI entrypoint for the Smart Financial Assistant."""
from __future__ import annotations

import time

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.routes import chat_router, health_router
from app.utils import logger


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Smart Financial Assistant",
        version="1.0.0",
        description="Grounded, deterministic financial-product assistant.",
    )

    origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins or ["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - start) * 1000
        logger.info(
            f"{request.method} {request.url.path} -> {response.status_code} "
            f"({elapsed_ms:.1f} ms)"
        )
        return response

    app.include_router(health_router)
    app.include_router(chat_router)

    @app.get("/")
    async def root() -> dict:
        return {
            "name": "Smart Financial Assistant",
            "version": app.version,
            "docs": "/docs",
        }

    return app


app = create_app()
