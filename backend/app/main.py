from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.settings import settings                      # noqa
from app.api.routes_health import router as health_router   # noqa
from app.api.routes_admin import router as admin_router     # noqa
from app.api.routes_reco import router as reco_router       # noqa
import threading

def create_app() -> FastAPI:
    app = FastAPI(title=settings.app_name, debug=settings.debug)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Shared state
    app.state.artifact = None
    app.state.artifact_lock = threading.Lock()
    app.state.artifact_version = 0
    app.state.min_ratings = settings.min_ratings


    app.include_router(health_router)
    app.include_router(admin_router)
    app.include_router(reco_router)
    return app

app = create_app()
