"""FastAPI router for file-related operations.

This module defines the API endpoints for uploading, retrieving, updating,
and deleting files. Each endpoint delegates the core logic to the
corresponding controller functions while handling authentication via the
`is_authenticated` dependency.
"""

from typing import List, Optional

from fastapi import APIRouter, status, UploadFile, Depends, HTTPException
from server.controllers.file import (
    _upload_files,
    _get_files,
    _delete_files,
    _update_files,
)
from server.middlewares.main import is_authenticated
from server.models.file import FileIds

router = APIRouter()


@router.post("/", status_code=status.HTTP_200_OK)
async def upload_files(
    files: List[UploadFile],
    is_server: Optional[List[bool]] = None,  # optional list
    current_user: dict = Depends(is_authenticated),
):
    """Upload one or more files.

    Args:
        files: List of files to be uploaded.
        is_server: Optional list indicating for each file whether it should be
            stored on the server. If omitted, defaults to ``False`` for all
            files.
        current_user: Authenticated user information injected by the
            ``is_authenticated`` dependency.

    Returns:
        The result of the ``_upload_files`` controller, typically a JSON
        response containing metadata about the uploaded files.

    Raises:
        HTTPException: Propagated from the controller if the upload fails.
    """
    if is_server is None:
        # Default to client‑side handling for all files when not provided.
        is_server = [False] * len(files)
    return await _upload_files(files, is_server, current_user)


@router.get("/")
async def get_files(current_user: dict = Depends(is_authenticated)):
    """Retrieve files accessible to the authenticated user.

    Args:
        current_user: Authenticated user information injected by the
            ``is_authenticated`` dependency.

    Returns:
        The result of the ``_get_files`` controller, typically a list of file
        metadata.

    Raises:
        HTTPException: Propagated from the controller if retrieval fails.
    """
    return await _get_files(current_user)


@router.put("/", status_code=status.HTTP_200_OK)
async def update_files(
    file_update_request: FileIds,
    current_user: dict = Depends(is_authenticated),
):
    """Update metadata or attributes of existing files.

    Args:
        file_update_request: A ``FileIds`` model containing identifiers and
            the new data for the files to be updated.
        current_user: Authenticated user information injected by the
            ``is_authenticated`` dependency.

    Returns:
        The result of the ``_update_files`` controller, typically a success
        message or the updated file data.

    Raises:
        HTTPException: Propagated from the controller if the update fails.
    """
    return await _update_files(file_update_request, current_user)


@router.delete("/", status_code=status.HTTP_200_OK)
async def delete_files(
    file_delete_request: FileIds,
    current_user: dict = Depends(is_authenticated),
):
    """Delete one or more files.

    Args:
        file_delete_request: A ``FileIds`` model specifying which files to
            delete.
        current_user: Authenticated user information injected by the
            ``is_authenticated`` dependency.

    Returns:
        The result of the ``_delete_files`` controller, typically a confirmation
        message.

    Raises:
        HTTPException: Propagated from the controller if deletion fails.
    """
    return await _delete_files(file_delete_request, current_user)