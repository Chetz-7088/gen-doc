"""FastAPI router for handling log retrieval requests.

This module defines a single endpoint that accepts a :class:`~server.models.logs.LogRequest`
payload and returns the corresponding logs for the authenticated user. The actual
business logic is delegated to :func:`~server.controllers.logs._get_logs`.
"""

from fastapi import APIRouter, Depends
from server.middlewares.main import is_authenticated
from server.models.logs import LogRequest
from server.controllers.logs import _get_logs

router = APIRouter()


@router.post("/")
async def get_logs(
    req: LogRequest,
    current_user: dict = Depends(is_authenticated),
):
    """Retrieve logs based on the supplied request.

    This endpoint validates the request payload, ensures the user is
    authenticated via the ``is_authenticated`` dependency, and then forwards
    the request to the internal ``_get_logs`` controller.

    Args:
        req: A :class:`~server.models.logs.LogRequest` instance containing
            filter criteria for the logs to be fetched.
        current_user: A dictionary representing the authenticated user,
            injected by the ``is_authenticated`` dependency.

    Returns:
        The result of :func:`~server.controllers.logs._get_logs`, typically a
        list or dictionary of log entries, depending on the controller's
        implementation.

    Raises:
        HTTPException: Propagated from the underlying controller if the
            request is invalid or the user lacks permission.
    """
    return await _get_logs(req, current_user)