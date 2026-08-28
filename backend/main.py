"""
FastAPI Application Entrypoint for Medical Evidence AI SaaS Platform.
"""

from __future__ import annotations

import logging
import time
import uuid
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend.dependencies import init_services
from backend.errors import (
    ApiException,
    api_exception_handler,
    http_exception_handler,
    unhandled_exception_handler,
    validation_exception_handler,
)
from backend.routes import router
from ai.configs.settings import get_settings
from backend.database import init_db

logger = logging.getLogger("api")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """
    Application lifespan context.
    Executes one-time warm initialization of database, retrieval, and generation singletons on startup.
    """
    settings = get_settings()
    logger.info("Initializing Medical Evidence SaaS Database...")
    try:
        init_db()
    except Exception as db_exc:
        logger.warning("Database initialization notice: %s", db_exc)

    logger.info("Initializing Clinical AI Retrieval & Generation Singletons...")
    init_services(settings)
    try:
        from backend.dependencies import get_retriever
        logger.info("Pre-warming neural embedding and retrieval cache on startup...")
        t_w0 = time.perf_counter()
        retriever = get_retriever()
        retriever.retrieve_pack("NICE Step 1 first-line hypertension treatment")
        logger.info("Startup warmup complete in %.2fs! Pipeline is hot and instant.", time.perf_counter() - t_w0)
    except Exception as warm_err:
        logger.warning("Warmup notice: %s", warm_err)
    yield
    logger.info("Medical Evidence SaaS Application shutting down...")


def create_app() -> FastAPI:
    """Application factory for Medical Evidence AI SaaS API."""
    settings = get_settings()

    app = FastAPI(
        title="Medical Evidence AI — Clinical SaaS API",
        description=(
            "Production-Grade Clinical Evidence as a Service Platform specialized in "
            "Adult Primary Hypertension guidelines (NICE NG136 & WHO 2021) with 3-tier safety guardrails, "
            "deterministic patient vignette analysis, side-by-side guideline diffing, and tenant isolation."
        ),
        version=settings.project.version,
        lifespan=lifespan,
    )

    # 1. Request ID Middleware
    @app.middleware("http")
    async def request_id_middleware(request: Request, call_next):
        req_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = req_id
        t0 = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        final_req_id = getattr(request.state, "request_id", req_id)
        response.headers["X-Request-ID"] = final_req_id
        response.headers["X-Response-Time-MS"] = f"{elapsed_ms:.2f}"
        return response

    # 2. CORS Middleware
    allowed_origins = [
        settings.api.frontend_origin,
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]
    unique_origins = list(dict.fromkeys(allowed_origins))

    app.add_middleware(
        CORSMiddleware,
        allow_origins=unique_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "OPTIONS", "DELETE", "PUT"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID", "X-Response-Time-MS", "X-RateLimit-Limit", "X-RateLimit-Remaining"],
    )

    # 3. Exception Handlers
    app.add_exception_handler(ApiException, api_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)

    # 4. Include Routers
    app.include_router(router)

    return app


app = create_app()


if __name__ == "__main__":
    import sys
    from pathlib import Path
    import uvicorn

    root = Path(__file__).resolve().parent.parent
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))

    cfg = get_settings()
    uvicorn.run(
        app,
        host="127.0.0.1",
        port=cfg.api.port,
        log_level=cfg.api.log_level.lower(),
    )

