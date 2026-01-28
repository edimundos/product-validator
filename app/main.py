"""FastAPI main application."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.config import get_settings
from app.db import init_db, close_db
from app.routes import projects, steps, runs, pdf


def _configure_logging(debug: bool) -> None:
    """Ensure application logs are emitted at INFO/DEBUG levels."""
    level = logging.DEBUG if debug else logging.INFO
    root_logger = logging.getLogger()
    if root_logger.handlers:
        root_logger.setLevel(level)
    else:
        logging.basicConfig(
            level=level,
            format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        )
    logging.getLogger("app").setLevel(level)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    # Startup
    settings = get_settings()
    _configure_logging(settings.debug)
    missing_keys = settings.validate_required_keys()
    if missing_keys:
        print(f"⚠️  Warning: Missing API keys: {', '.join(missing_keys)}")
        print("   Some features will not work without these keys.")
        print("   Set them in your .env file.")

    await init_db()
    print("✅ Database initialized")

    yield

    # Shutdown
    await close_db()


app = FastAPI(
    title="Validator AI",
    description="Product validation web app with AI-generated artifacts",
    version="0.1.0",
    lifespan=lifespan,
)

# Mount static files
app.mount("/static", StaticFiles(directory="app/static"), name="static")

# Include routers
app.include_router(projects.router)
app.include_router(steps.router)
app.include_router(runs.router)
app.include_router(pdf.router)


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}
