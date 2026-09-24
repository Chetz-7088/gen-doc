"""Report API routes.

This module defines FastAPI routes for handling report resources. The routes
provide endpoints to retrieve a single report, retrieve all reports for the
authenticated user, and delete a report. Authentication is enforced via the
``is_authenticated`` dependency, and the actual business logic is delegated to
the controller functions in :pymod:`server.controllers.report`.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from server.middlewares.main import is_authenticated
from db.db import db
from bson import ObjectId
from typing import Optional
from server.controllers.report import _get_report, _get_reports, _delete_report

router = APIRouter()


@router.get("/{report_id}")
async def get_report(
    report_id: str,
    current_user: dict = Depends(is_authenticated),
    filter: Optional[str] = Query(
        None, description="Filter for the report"
    ),
    imsi: Optional[str] = Query(
        None, description="IMSI for the report"
    ),
):
    """Retrieve a single report.

    Args:
        report_id: The identifier of the report to retrieve.
        current_user: The authenticated user dictionary injected by the
            ``is_authenticated`` dependency.
        filter: Optional filter string to apply to the report data.
        imsi: Optional IMSI value to narrow the report scope.

    Returns:
        The report data as returned by :func:`_get_report`.

    Raises:
        HTTPException: Propagated from the controller if the report cannot be
            found or the user lacks permission.
    """
    return await _get_report(report_id, current_user, filter, imsi)


@router.get("/")
async def get_reports(
    current_user: dict = Depends(is_authenticated),
):
    """Retrieve all reports accessible to the authenticated user.

    Args:
        current_user: The authenticated user dictionary injected by the
            ``is_authenticated`` dependency.

    Returns:
        A list of reports as returned by :func:`_get_reports`.

    Raises:
        HTTPException: Propagated from the controller if an error occurs while
            fetching reports.
    """
    return await _get_reports(current_user)


@router.delete("/{report_id}")
async def delete_report(
    report_id: str,
    current_user: dict = Depends(is_authenticated),
):
    """Delete a specific report.

    Args:
        report_id: The identifier of the report to delete.
        current_user: The authenticated user dictionary injected by the
            ``is_authenticated`` dependency.

    Returns:
        The result of the deletion operation as returned by
        :func:`_delete_report`.

    Raises:
        HTTPException: Propagated from the controller if the report cannot be
            deleted (e.g., not found or insufficient permissions).
    """
    return await _delete_report(report_id, current_user)