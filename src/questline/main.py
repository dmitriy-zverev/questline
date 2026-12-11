from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from questline import __version__
from questline.api.auth import router as auth_router
from questline.api.health import router as health_router
from questline.api.quest_templates import router as quest_templates_router
from questline.infrastructure.settings import settings


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_title,
        version=__version__,
        description=settings.app_description,
    )

    if settings.app_env == "development":
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.allow_origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    app.include_router(health_router)
    app.include_router(auth_router)
    app.include_router(quest_templates_router)
    return app


app = create_app()
