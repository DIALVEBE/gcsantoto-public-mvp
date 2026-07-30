"""FastAPI application factory for gcSantoto."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.interfaces.api.routers.auth import router as auth_router
from app.interfaces.api.routers.admin import router as admin_router
from app.interfaces.api.routers.environmental import router as environmental_router
from app.interfaces.api.routers.evidence_review import router as evidence_review_router
from app.interfaces.api.routers.innovation import router as innovation_router
from app.interfaces.api.routers.internationalization import router as internationalization_router
from app.interfaces.api.routers.pedagogical import router as pedagogical_router
from app.interfaces.api.routers.reports import router as reports_router
from app.interfaces.api.routers.saber_pro import router as saber_pro_router
from app.interfaces.api.routers.syllabus import router as syllabus_router
from app.interfaces.api.routers.teacher_submissions import router as teacher_submissions_router


def create_app() -> FastAPI:
    """Create and configure the FastAPI app.

    Returns:
        FastAPI: Configured application instance.
    """

    settings = get_settings()
    app = FastAPI(title=settings.app_name)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=_parse_cors_origins(settings.cors_origins),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["Content-Disposition"],
    )
    app.include_router(auth_router, prefix=settings.api_prefix)
    app.include_router(admin_router, prefix=settings.api_prefix)
    app.include_router(syllabus_router, prefix=settings.api_prefix)
    app.include_router(environmental_router, prefix=settings.api_prefix)
    app.include_router(evidence_review_router, prefix=settings.api_prefix)
    app.include_router(pedagogical_router, prefix=settings.api_prefix)
    app.include_router(internationalization_router, prefix=settings.api_prefix)
    app.include_router(reports_router, prefix=settings.api_prefix)
    app.include_router(saber_pro_router, prefix=settings.api_prefix)
    app.include_router(innovation_router, prefix=settings.api_prefix)
    app.include_router(teacher_submissions_router, prefix=settings.api_prefix)
    return app


def _parse_cors_origins(raw_origins: str) -> list[str]:
    """Parse comma-separated CORS origins from configuration.

    Args:
        raw_origins: Comma-separated list of allowed browser origins.

    Returns:
        list[str]: Clean origin values accepted by CORSMiddleware.
    """

    return [origin.strip() for origin in raw_origins.split(",") if origin.strip()]


app = create_app()
