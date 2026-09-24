"""Health controller module.

Provides an endpoint to check the liveness of the Mini Tools server.
"""

from fastapi import HTTPException, status
from config import settings


async def c_health():
    """Check server health status.

    Returns a tuple containing a descriptive message and a data dictionary
    indicating that the server is alive.

    Returns:
        tuple: A pair where the first element is a string message and the second
        element is a dictionary with a ``results`` key containing the health
        status.

    Raises:
        HTTPException: If an unexpected error occurs and the application is not
        running in debug mode, an HTTP 500 error is raised with the exception
        detail.
        Exception: Re‑raised directly when ``settings.DEBUG`` is True to aid
        debugging.
    """
    try:
        # Basic health payload indicating the service is alive.
        res = {"alive": True}

        # Human‑readable message for the health endpoint.
        message = "Mini Tools server"

        # Wrap the result in a consistent response structure.
        data = {"results": res}

        return message, data
    except Exception as e:
        # In debug mode, propagate the original exception for visibility.
        if settings.DEBUG:
            raise e
        # In production, hide internal details behind a generic HTTP error.
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )