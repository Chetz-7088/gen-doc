"""FastAPI routes for analysis tasks.

This module defines the HTTP endpoints related to analysis operations.
It provides routes to start an analysis, stream its status updates,
and retrieve the final status of a specific analysis task.

The routes delegate the actual business logic to controller functions
defined in :pymod:`server.controllers.analyse`.
Authentication is enforced via the :pyfunc:`server.middlewares.main.is_authenticated`
dependency where required.
"""

from fastapi import APIRouter, Depends, status
from server.controllers.analyse import (
    _get_status,
    _analyse,
    stream_status,
)
from server.middlewares.main import is_authenticated
from server.models.file import AnalyseRequest

router = APIRouter()


@router.post("/", status_code=status.HTTP_200_OK)
async def analyse(
    req: AnalyseRequest,
    current_user: dict = Depends(is_authenticated)
):
    """Start a new analysis task.

    This endpoint receives an :class:`AnalyseRequest` payload,
    validates the authenticated user, and forwards the request to the
    analysis controller.

    Args:
        req: The request body containing analysis parameters.
        current_user: Dictionary representing the authenticated user,
            injected by the ``is_authenticated`` dependency.

    Returns:
        The result of the analysis initiation, typically a task identifier
        or a detailed response defined by the controller.

    Raises:
        Any exception raised by the underlying controller is propagated
        to the FastAPI exception handling mechanism.
    """
    return await _analyse(req, current_user)


@router.get("/stream/{task_id}")
async def stream_task_status(
    task_id: str
):
    """Stream real‑time status updates for a given analysis task.

    This endpoint establishes a streaming response that yields incremental
    status information as the analysis progresses.

    Args:
        task_id: The unique identifier of the analysis task to monitor.

    Returns:
        An asynchronous generator yielding status updates, as provided by
        :func:`server.controllers.analyse.stream_status`.

    Raises:
        Any exception raised by the underlying controller is propagated.
    """
    return await stream_status(task_id)


@router.get("/{task_id}")
async def get_status(
    task_id: str,
    current_user: dict = Depends(is_authenticated)
):
    """Retrieve the final status of a completed analysis task.

    The endpoint requires authentication and returns the stored result
    or current state of the specified task.

    Args:
        task_id: The unique identifier of the analysis task.
        current_user: Dictionary representing the authenticated user,
            injected by the ``is_authenticated`` dependency.

    Returns:
        The status information for the requested task, as returned by
        :func:`server.controllers.analyse._get_status`.

    Raises:
        Any exception raised by the underlying controller is propagated.
    """
    return await _get_status(task_id)