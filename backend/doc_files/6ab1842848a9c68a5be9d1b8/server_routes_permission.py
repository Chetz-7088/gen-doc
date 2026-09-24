"""Permission route definitions for the FastAPI application.

This module defines the API endpoints related to permission management.
It uses the FastAPI router to expose a GET endpoint that retrieves
permissions data via the corresponding controller function. Access to
the endpoint is restricted to admin users through the ``is_admin``
dependency.
"""

from fastapi import APIRouter, Depends, status
from server.controllers.permission import (
    _get_permissions,
)
from server.middlewares.main import is_admin
from server.models.response import Res

# Initialize the router that will be included in the main FastAPI app.
router = APIRouter()


@router.get("/", status_code=status.HTTP_200_OK, response_model=Res)
async def get_permissions(current_user: dict = Depends(is_admin)):
    """Retrieve the list of permissions.

    This endpoint fetches permission data using the ``_get_permissions``
    controller function. It is protected by the ``is_admin`` dependency,
    ensuring that only users with administrative privileges can access it.

    Args:
        current_user (dict, optional): The authenticated admin user
            injected by the ``is_admin`` dependency. Defaults to ``Depends(is_admin)``.

    Returns:
        Res: A response model containing a message string and the
            permissions data payload.

    Raises:
        HTTPException: Propagated from the controller if an error occurs
            while fetching permissions.
    """
    msg, data = await _get_permissions()
    return Res(message=msg, data=data)