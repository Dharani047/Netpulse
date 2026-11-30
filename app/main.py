from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
import re
import time
import uuid

import structlog
from fastapi import Request
from fastapi_offline import FastAPIOffline

from app.db import models as _db_models  # noqa: F401
from app.config import REPOSITORY_BACKEND
from app.db.collections import ensure_indexes
from app.db.mongo import close_mongo_client, get_db as get_mongo_db
from app.logging_config import configure_logging
from app.routes.devices import router

configure_logging()
logger = structlog.get_logger("netpulse.app")

@asynccontextmanager
async def lifespan(_: FastAPIOffline) -> AsyncIterator[None]:
	if REPOSITORY_BACKEND == "mongo":
		ensure_indexes(get_mongo_db())
	try:
		yield
	finally:
		close_mongo_client()


app = FastAPIOffline(title="NetPulse", lifespan=lifespan)
app.include_router(router)


@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
	structlog.contextvars.clear_contextvars()
	supplied_id = request.headers.get("X-Request-ID")
	request_id = supplied_id if supplied_id and re.fullmatch(r"[A-Za-z0-9_-]{1,64}", supplied_id) else uuid.uuid4().hex
	structlog.contextvars.bind_contextvars(request_id=request_id)
	started = time.perf_counter()
	status_code = 500
	try:
		response = await call_next(request)
		status_code = response.status_code
		response.headers["X-Request-ID"] = request_id
		return response
	except Exception as error:
		logger.error("unexpected_error", exception_type=type(error).__name__)
		raise
	finally:
		route = request.scope.get("route")
		logger.info(
			"request_completed",
			method=request.method,
			path=getattr(route, "path", None) or "<unmatched>",
			status_code=status_code,
			duration_ms=round((time.perf_counter() - started) * 1000, 3),
		)
		structlog.contextvars.clear_contextvars()