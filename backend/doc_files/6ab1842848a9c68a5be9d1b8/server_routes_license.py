"""License route definitions for the FastAPI application.

This module defines the API endpoints related to license management,
including uploading a new license file and validating the existing
license. The routes are registered on an ``APIRouter`` instance that can
be included in the main FastAPI app.

Endpoints:
- POST /upload: Upload a license file.
- GET /validate: Validate the current license.
"""

from fastapi import APIRouter, Depends, UploadFile, status

from server.middlewares.main import is_authenticated
from server.controllers.license import _upload_license, _validate_license

router = APIRouter()


@router.post("/upload", status_code=status.HTTP_200_OK)
async def upload_license(
    file: UploadFile,
    current_user: dict = Depends(is_authenticated),
):
    """Upload a license file.

    This endpoint receives a license file uploaded by an authenticated
    user and forwards it to the controller layer for processing.

    Args:
        file: The uploaded license file provided by the client.
        current_user: The authenticated user information injected by the
            ``is_authenticated`` dependency.

    Returns:
        The result returned by ``_upload_license`` which typically includes
        a success message or details about any processing errors.

    Raises:
        Any exception raised by ``_upload_license`` will propagate to the
        FastAPI exception handlers.
    """
    return await _upload_license(file, current_user)


@router.get("/validate", status_code=status.HTTP_200_OK)
async def validate_license():
    """Validate the current license.

    This endpoint triggers validation of the stored license and returns
    the validation outcome.

    Returns:
        The result from ``_validate_license``, usually a dict indicating
        whether the license is valid and any related metadata.

    Raises:
        Any exception raised by ``_validate_license`` will propagate to the
        FastAPI exception handlers.
    """
    return await _validate_license()