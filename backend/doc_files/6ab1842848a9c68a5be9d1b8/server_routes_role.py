"""FastAPI router for role management endpoints.

This module defines the API routes related to role operations such as creating,
retrieving, updating, and deleting roles. All routes are protected by the
``is_admin`` dependency, ensuring that only administrators can access them.
"""

from fastapi import APIRouter, Depends
from server.middlewares.main import is_admin
from server.controllers.role import (
    _create_role,
    _get_roles,
    _update_role,
    _delete_role,
)
from server.models.role import Role, UpdateRole
from server.models.response import Res

router = APIRouter()


@router.post("/", response_model=Res)
async def create_role(
    role: Role, current_user: dict = Depends(is_admin)
) -> Res:
    """Create a new role.

    Args:
        role: The role data to be created, validated against the ``Role`` model.
        current_user: The authenticated admin user injected by the ``is_admin``
            dependency. The value is not used directly but ensures the caller
            has admin privileges.

    Returns:
        A ``Res`` instance containing a message and the created role data.

    Raises:
        Any exception raised by the underlying controller will propagate to
        FastAPI's exception handlers.
    """
    msg, data = await _create_role(role)
    return Res(message=msg, data=data)


@router.get("/")
async def get_roles(
    current_user: dict = Depends(is_admin)
) -> Res:
    """Retrieve a list of all roles.

    Args:
        current_user: The authenticated admin user injected by the ``is_admin``
            dependency.

    Returns:
        A ``Res`` instance containing a message and a list of role objects.

    Raises:
        Any exception raised by the underlying controller will propagate to
        FastAPI's exception handlers.
    """
    msg, data = await _get_roles()
    return Res(message=msg, data=data)


@router.put("/{role_id}", response_model=Res)
async def update_role(
    role_id: str,
    role: UpdateRole,
    current_user: dict = Depends(is_admin),
) -> Res:
    """Update an existing role.

    Args:
        role_id: The unique identifier of the role to update.
        role: The role fields to update, validated against the ``UpdateRole``
            model.
        current_user: The authenticated admin user injected by the ``is_admin``
            dependency.

    Returns:
        A ``Res`` instance containing a message and the updated role data.

    Raises:
        Any exception raised by the underlying controller will propagate to
        FastAPI's exception handlers.
    """
    msg, data = await _update_role(role_id, role)
    return Res(message=msg, data=data)


@router.delete("/{role_id}", response_model=Res)
async def delete_role(
    role_id: str, current_user: dict = Depends(is_admin)
) -> Res:
    """Delete a role by its identifier.

    Args:
        role_id: The unique identifier of the role to delete.
        current_user: The authenticated admin user injected by the ``is_admin``
            dependency.

    Returns:
        A ``Res`` instance containing a message and any relevant data about the
        deletion operation.

    Raises:
        Any exception raised by the underlying controller will propagate to
        FastAPI's exception handlers.
    """
    msg, data = await _delete_role(role_id)
    return Res(message=msg, data=data)