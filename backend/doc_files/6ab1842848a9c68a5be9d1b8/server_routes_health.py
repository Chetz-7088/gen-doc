"""Health check route definitions for the FastAPI application.

This module defines a single GET endpoint at the root path (``/``) that
provides a basic health‑check response. The endpoint delegates the actual
health‑check logic to :func:`server.controllers.health._health` and wraps
the result in the :class:`server.models.response.Res` response model.
"""

from fastapi import APIRouter, status

from server.controllers.health import _health
from server.models.response import Res

# Router instance used by the FastAPI application to include health routes.
router = APIRouter()


@router.get("/", status_code=status.HTTP_200_OK, response_model=Res)
def health() -> Res:
    """Health check endpoint.

    Calls the internal ``_health`` controller to retrieve a status message
    and optional data payload, then returns a ``Res`` model instance.

    Returns:
        Res: Response model containing the health‑check message and data.

    """
    message, data = _health()
    return Res(message=message, data=data)