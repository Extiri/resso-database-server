"""
Resso Remote Backend — standalone Python server

Provides a REST API compatible with Resso's built-in HTTP API, enabling
the Resso Mac app (or any HTTP client) to use this server as a shared
remote asset database.
"""

import logging
import sys
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.infrastructure.config import settings
import app.infrastructure.database as db_module
from app.services.seed import seed_templates
from app.routers import assets, templates, tags


@asynccontextmanager
async def lifespan(app: FastAPI):
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    logger = logging.getLogger("resso-server")

    logger.info("Initializing database: %s", settings.database_url)
    await db_module.init_db(settings.database_url)

    async with db_module.async_session_maker() as session:
        await seed_templates(session)

    token_count = len(settings.tokens)
    if token_count == 0:
        logger.warning(
            "No authentication tokens configured! Set RESSO_TOKENS or "
            "RESSO_TOKEN environment variable. All requests will be rejected."
        )
    else:
        logger.info("Configured %d token(s): %s", token_count,
                     ", ".join(settings.tokens.values()))

    logger.info("Server starting on %s:%d", settings.host, settings.port)
    yield
    logger.info("Shutting down database connections")
    await db_module.close_db()


app = FastAPI(
    title="Resso Remote Backend",
    description="Standalone backend compatible with Resso's built-in HTTP API",
    version="1.0.0",
    lifespan=lifespan,
)

origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
allow_creds = origins != ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=allow_creds,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger = logging.getLogger("resso-server")
    logger.error("Unhandled error on %s %s: %s", request.method, request.url, exc,
                 exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error"},
    )


@app.get("/health")
async def health():
    if not settings.tokens:
        raise HTTPException(
            status_code=503,
            detail="Server token not configured. Set RESSO_TOKENS or RESSO_TOKEN in environment.",
        )
    return {"status": "ok"}


app.include_router(assets.router, tags=["assets"])
app.include_router(templates.router, tags=["templates"])
app.include_router(tags.router, tags=["tags"])


def main():
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        log_level=settings.log_level.lower(),
        reload=False,
    )


if __name__ == "__main__":
    main()
