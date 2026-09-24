"""Main entry point for the FastAPI application.

This module configures the FastAPI app, sets up database connectivity,
adds CORS middleware, serves static assets, registers API routes, and
exposes Prometheus metrics. The application is intended to be used as a
backend for the *Minitools* project.
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from prometheus_fastapi_instrumentator import Instrumentator
from starlette.responses import RedirectResponse

from router import router
from db import db


@asynccontextmanager
async def startup(app: FastAPI):
    """Application lifespan context manager.

    This function is executed when the FastAPI application starts up.
    It establishes a connection to the database and ensures that the
    connection is properly closed when the application shuts down.

    Args:
        app: The FastAPI instance being started.

    Yields:
        None. Control is yielded back to FastAPI after the database
        connection is established.

    Raises:
        Exception: Propagates any exception raised during database
        connection setup.
    """
    await db.connect()
    try:
        yield
    finally:
        # Ensure the database connection is closed on shutdown.
        await db.disconnect()


# Create the FastAPI application with a custom lifespan handler.
app = FastAPI(lifespan=startup, title="Minitools")

# Instrument the app with Prometheus metrics and expose the /metrics endpoint.
Instrumentator().instrument(app).expose(app)

# Configure CORS to allow requests from trusted origins.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:4200",
        "https://localhost:4200",
        "http://10.254.53.46:4003",
        "https://10.254.53.46:4003",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve static files located in the "assets" directory under the /assets path.
app.mount("/assets", StaticFiles(directory="assets"), name="assets")


@app.get("/", include_in_schema=False)
async def root() -> RedirectResponse:
    """Redirect the root URL to the automatically generated API docs.

    Returns:
        RedirectResponse: A response that redirects the client to the
        `/docs` endpoint where the Swagger UI is hosted.
    """
    return RedirectResponse(url="/docs")


# Include the main API router under the /api prefix.
app.include_router(router, prefix="/api")