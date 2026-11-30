from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from questline import __version__
from questline.api.auth import router as auth_router
from questline.api.health import router as health_router
from questline.infrastructure.settings import settings


def create_app() -> FastAPI:
    app = FastAPI(
        title="questline",
        version=__version__,
        description="Life-RPG backend: quests, append-only XP ledger, weekly boss.",
    )

    if settings.app_env == "development":
        app.add_middleware(
            CORSMiddleware,
            allow_origins=["http://localhost:5173"],
            allow_credentials=False,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    app.include_router(health_router)
    app.include_router(auth_router)
    return app


app = create_app()
