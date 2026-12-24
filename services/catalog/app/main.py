from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import models  # noqa: F401  (registers the tables)
from app.db import Base, SessionLocal, engine
from app.errors import install_error_handlers
from app.routes import router
from app.seed import seed_sample_data

SERVICE_NAME = "catalog"


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed_sample_data(db)
    yield


app = FastAPI(title=f"CampusEats {SERVICE_NAME} service", lifespan=lifespan)
install_error_handlers(app)
app.include_router(router)


@app.get("/health", summary="Health check", description="Returns ok when the service is up.")
def health() -> dict:
    return {"status": "ok", "service": SERVICE_NAME}