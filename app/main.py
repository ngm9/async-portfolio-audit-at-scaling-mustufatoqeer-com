from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.database import engine
from app.exceptions import TradingAppError
from app.logging_config import configure_logging, get_logger
from app.middleware import RequestContextMiddleware
from app.routes import api, compliance, health

configure_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("application_starting")
    yield
    await engine.dispose()
    logger.info("application_shutdown")


app = FastAPI(
    title="Trading Portfolio API",
    description="High-throughput async trading, portfolio, and compliance audit API.",
    version="1.0.0",
    lifespan=lifespan,
)
app.add_middleware(RequestContextMiddleware)
app.include_router(health.router, prefix="/health")
app.include_router(api.router, prefix="/api")
app.include_router(compliance.router, prefix="/api/compliance")


@app.exception_handler(TradingAppError)
async def trading_app_error_handler(
    request: Request, exc: TradingAppError
) -> JSONResponse:
    logger.error(
        "unhandled_domain_error path=%s error=%s",
        request.url.path,
        exc,
        extra={"request_id": getattr(request.state, "request_id", "-")},
    )
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})
