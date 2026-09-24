"""User route definitions for the FastAPI application.

This module defines the HTTP endpoints related to user management,
including registration, authentication, retrieval, update, deletion,
and token refresh functionality. Each endpoint delegates business logic
to the corresponding controller functions.
"""

from fastapi import APIRouter, Depends, Body, status, Response, Request, HTTPException
from server.middlewares.main import is_admin, is_authenticated
from server.models.response import TokenResponse
from server.models.user import UserRegister, UserLogin, RefreshRequest
from server.controllers.user import (
    _register,
    _login,
    _get_user,
    _update_user,
    _delete_user,
    _get_users,
    _refresh_token,
)

router = APIRouter()


@router.post(
    "/register", status_code=status.HTTP_201_CREATED, response_model=TokenResponse
)
async def register(
    req: UserRegister,
    response: Response,
    current_user: dict = Depends(is_admin),
) -> TokenResponse:
    """Register a new user (admin only).

    Args:
        req: The user registration payload.
        response: FastAPI response object used to set cookies.
        current_user: The authenticated admin user injected by dependency.

    Returns:
        TokenResponse: Contains the newly created access token.

    Raises:
        HTTPException: Propagated from the controller if registration fails.
    """
    token, r_token = await _register(req, current_user)

    # Set the refresh token as an HttpOnly cookie.
    response.set_cookie(
        key="refresh_token",
        value=r_token,
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=60 * 60 * 24 * 7,
    )

    return TokenResponse(access_token=token)


@router.post("/login", response_model=TokenResponse)
async def login(req: UserLogin, response: Response) -> TokenResponse:
    """Authenticate a user and issue JWT tokens.

    Args:
        req: The login payload containing credentials.
        response: FastAPI response object used to set cookies.

    Returns:
        TokenResponse: Contains the access token for the authenticated user.

    Raises:
        HTTPException: Propagated from the controller if authentication fails.
    """
    token, r_token = await _login(req)

    # Store the refresh token in a cookie (not HttpOnly to allow client‑side access if needed).
    response.set_cookie(
        key="refresh_token",
        value=r_token,
        httponly=True,
        samesite="lax",
        max_age=60 * 60 * 24 * 7,
    )
    
    return TokenResponse(access_token=token)


@router.get("/")
async def get_users(current_user: dict = Depends(is_admin)) -> dict:
    """Retrieve a list of all users (admin only).

    Args:
        current_user: The authenticated admin user injected by dependency.

    Returns:
        dict: A dictionary with a single key ``users`` containing the list of users.

    Raises:
        HTTPException: Propagated from the controller if retrieval fails.
    """
    users = await _get_users(current_user)
    return {"users": users}


@router.get("/{user_id}")
async def get_user(user_id: str, current_user: dict = Depends(is_authenticated)) -> dict:
    """Retrieve a single user's details.

    Args:
        user_id: Identifier of the user to retrieve.
        current_user: The authenticated user injected by dependency.

    Returns:
        dict: A dictionary with a single key ``user`` containing the user data.

    Raises:
        HTTPException: Propagated from the controller if the user is not found.
    """
    user = await _get_user(user_id)
    return {"user": user}


@router.put("/{user_id}", response_model=dict)
async def update_user(
    user_id: str,
    hashed_password: str = Body(None),
    role: str = Body(None),
    current_user: dict = Depends(is_admin),
) -> dict:
    """Update a user's password and/or role (admin only).

    Args:
        user_id: Identifier of the user to update.
        hashed_password: New hashed password (optional).
        role: New role for the user (optional).
        current_user: The authenticated admin user injected by dependency.

    Returns:
        dict: Result of the update operation as returned by the controller.

    Raises:
        HTTPException: Propagated from the controller if the update fails.
    """
    return await _update_user(user_id, hashed_password, role, current_user)


@router.delete("/{user_id}", response_model=dict)
async def delete_user(user_id: str, current_user: dict = Depends(is_admin)) -> dict:
    """Delete a user from the system (admin only).

    Args:
        user_id: Identifier of the user to delete.
        current_user: The authenticated admin user injected by dependency.

    Returns:
        dict: Result of the deletion operation as returned by the controller.

    Raises:
        HTTPException: Propagated from the controller if deletion fails.
    """
    return await _delete_user(user_id, current_user)


@router.post("/refresh", response_model=TokenResponse)
async def refresh(
    req: RefreshRequest,
    request: Request,
    response: Response,
) -> TokenResponse:
    """Refresh the access token using a valid refresh token.

    Args:
        req: Payload containing any additional data required for refresh (currently unused).
        request: FastAPI request object to read cookies.
        response: FastAPI response object used to set the new refresh token cookie.

    Returns:
        TokenResponse: Contains the newly issued access token.

    Raises:
        HTTPException: If the refresh token cookie is missing or invalid.
    """
    r_token = request.cookies.get("refresh_token")

    if not r_token:
        raise HTTPException(status_code=401, detail="Refresh token missing")
    
    new_access_token, new_refresh_token = await _refresh_token(r_token)

    # Update the refresh token cookie with the new value.
    response.set_cookie(
        key="refresh_token",
        value=new_refresh_token,
        httponly=True,
        samesite="lax",
        max_age=60 * 60 * 24 * 7,
    )

    return TokenResponse(access_token=new_access_token)