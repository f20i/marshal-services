from contextlib import asynccontextmanager
from os import getenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from marshal_database import make_engine, make_session_factory
import uvicorn
import logging

from routers import device_router
# from .webhooks import router as webhooks_router

logging.basicConfig(level=logging.INFO)

class Settings:
    host: str = "0.0.0.0"
    port: int = int(getenv("PORT", 8000))
    cors_allow_origins: str = "*"
    database_url: str = getenv("DATABASE_URL", None)

settings = Settings()
engine = make_engine(settings.database_url)
session_factory = make_session_factory(engine)

@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.settings = settings
    app.state.session_factory = session_factory
    # app.state.telemetry

    yield

def create_app() -> FastAPI:
    app = FastAPI(title="Marshal", lifespan=lifespan, root_path="/api")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[o.strip() for o in settings.cors_allow_origins.split(",") if o.strip()],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(device_router)
    # app.include_router(webhooks_router)
    return app

app = create_app()

def main() -> None:
    uvicorn.run(app, host=settings.host, port=settings.port)

if __name__ == "__main__":
    main()
