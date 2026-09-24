"""controllers.jwt
~~~~~~~~~~~~~~~~~~
Controller module for handling JWT decoding operations.

This module provides an asynchronous function `c_decode` that decodes a JWT
payload using the `Jwt` utility class. It returns a success message and the
decoded data, or raises an appropriate HTTP exception on failure.
"""

from fastapi import HTTPException, status
from config import settings
from src.jwt import Jwt


async def c_decode(payload):
    """Decode a JWT payload.

    This function attempts to decode the provided JWT `payload` using the
    `Jwt` utility. On success, it returns a tuple containing a success
    message and a dictionary with the decoded results. If an error occurs,
    the function either re‑raises the original exception (when debugging is
    enabled) or raises an `HTTPException` with a 500 status code.

    Args:
        payload: The JWT payload to decode. The expected type depends on the
            implementation of :class:`src.jwt.Jwt.decode`.

    Returns:
        tuple: A pair ``(message, data)`` where ``message`` is a string
        indicating success and ``data`` is a dictionary with a single key
        ``"results"`` mapping to the decoded payload.

    Raises:
        HTTPException: If decoding fails and ``settings.DEBUG`` is ``False``.
        Exception: The original exception is re‑raised when ``settings.DEBUG``
        is ``True``.
    """
    try:
        # Attempt to decode the JWT payload using the Jwt utility.
        res = Jwt().decode(payload)

        message = "Token decoded successfully"
        data = {"results": res}

        return message, data
    except Exception as e:
        # In debug mode, propagate the original exception for easier tracing.
        if settings.DEBUG:
            raise e
        # In production, hide internal details behind a generic HTTP 500 error.
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )