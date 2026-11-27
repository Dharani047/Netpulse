from fastapi import FastAPI

from app.db import models as _db_models  # noqa: F401
from app.routes.devices import router

app = FastAPI(title="NetPulse")
app.include_router(router)