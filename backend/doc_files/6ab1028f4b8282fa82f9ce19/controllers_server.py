"""controllers.server
~~~~~~~~~~~~~~~~~~~

Controller layer for server‑related operations.

This module provides asynchronous controller functions that interact with the
:class:`src.server.Server` service class. Each controller handles exceptions
uniformly: in production a generic ``HTTPException`` with a 500 status code is
raised, while in debug mode the original exception is re‑raised to aid
troubleshooting.

The functions return a tuple ``(message, data)`` where ``message`` is a human‑readable
string and ``data`` is a dictionary containing the operation result under the
``"results"`` key.
"""

from fastapi import HTTPException, status
from config import settings
from src.server import Server


async def c_get_servers():
    """Retrieve a list of servers.

    Returns:
        tuple: A pair ``(message, data)`` where ``message`` is a success string
        and ``data`` is a dict with a ``"results"`` key containing the server list.

    Raises:
        HTTPException: If an unexpected error occurs and ``settings.DEBUG`` is
        ``False``. The exception carries a 500 status code and the original error
        message.
    """
    try:
        # Instantiate the service class and fetch servers asynchronously.
        s = Server()
        res = await s.get_servers()

        message = "Fetched servers successfully"
        data = {"results": res}
        return message, data
    except Exception as e:
        # In debug mode re‑raise the original exception for visibility.
        if settings.DEBUG:
            raise e
        # In production hide internal details behind a generic HTTP 500 error.
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


async def c_add_server(payload):
    """Create a new server entry.

    Args:
        payload (dict): The server data to be added.

    Returns:
        tuple: ``(message, data)`` with a success message and the created server
        information under the ``"results"`` key.

    Raises:
        HTTPException: If server creation fails or an unexpected error occurs.
        The response uses a 500 status code and includes the error detail.
    """
    try:
        s = Server()
        res = await s.add_server(payload)

        # ``add_server`` should return a truthy value on success.
        if not res:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create server",
            )

        message = "Added server successfully"
        data = {"results": res}
        return message, data
    except Exception as e:
        if settings.DEBUG:
            raise e
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


async def c_get_memory(payload):
    """Fetch memory information for a given server.

    Args:
        payload (dict): Parameters identifying the target server.

    Returns:
        tuple: ``(message, data)`` containing a success message and memory details
        under the ``"results"`` key.

    Raises:
        HTTPException: If memory retrieval fails or an unexpected error occurs.
    """
    try:
        # ``get_memory`` is assumed to be a synchronous call.
        res = Server().get_memory(payload)

        if not res:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to get memory",
            )

        message = "Fetched memory successfully"
        data = {"results": res}
        return message, data
    except Exception as e:
        if settings.DEBUG:
            raise e
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


async def c_get_storage(payload):
    """Fetch storage information for a given server.

    Args:
        payload (dict): Parameters identifying the target server.

    Returns:
        tuple: ``(message, data)`` with a success message and storage details
        under the ``"results"`` key.

    Raises:
        HTTPException: If storage retrieval fails or an unexpected error occurs.
    """
    try:
        res = Server().get_storage(payload)

        if not res:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to get storage",
            )

        message = "Fetched storage successfully"
        data = {"results": res}
        return message, data
    except Exception as e:
        if settings.DEBUG:
            raise e
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


async def c_get_ports(payload):
    """Fetch port information for a given server.

    Args:
        payload (dict): Parameters identifying the target server.

    Returns:
        tuple: ``(message, data)`` with a success message and port details
        under the ``"results"`` key.

    Raises:
        HTTPException: If port retrieval fails or an unexpected error occurs.
    """
    try:
        res = Server().get_ports(payload)

        if not res:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to get ports",
            )

        message = "Fetched ports successfully"
        data = {"results": res}
        return message, data
    except Exception as e:
        if settings.DEBUG:
            raise e
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


async def c_get_system(payload):
    """Fetch system information for a given server.

    Args:
        payload (dict): Parameters identifying the target server.

    Returns:
        tuple: ``(message, data)`` with a success message and system details
        under the ``"results"`` key.

    Raises:
        HTTPException: If system retrieval fails or an unexpected error occurs.
    """
    try:
        res = Server().get_system(payload)

        if not res:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to get system",
            )

        message = "Fetched system successfully"
        data = {"results": res}
        return message, data
    except Exception as e:
        if settings.DEBUG:
            raise e
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )