"""controllers.server
~~~~~~~~~~~~~~~~~~~

Controller layer for server-related operations. Provides asynchronous functions that
interact with the :class:`src.server.Server` service class and translate any
exceptions into appropriate FastAPI HTTP errors. Each function returns a tuple
containing a human‑readable message and a dictionary with the operation result.

The module respects the ``DEBUG`` flag from :mod:`config.settings`; when debugging
is enabled the original exception is re‑raised to aid troubleshooting, otherwise
a generic ``HTTPException`` with a 500 status code is raised.
"""

from fastapi import HTTPException, status
from config import settings
from src.server import Server


async def c_get_servers():
    """Retrieve a list of servers.

    Returns:
        tuple: A pair ``(message, data)`` where ``message`` is a success string
        and ``data`` is a dictionary with a ``"results"`` key containing the
        server list.

    Raises:
        HTTPException: If an unexpected error occurs and ``settings.DEBUG`` is
        ``False``. The original exception is re‑raised when debugging is enabled.
    """
    try:
        s = Server()
        res = await s.get_servers()

        message = "Fetched servers successfully"
        data = {"results": res}

        return message, data
    except Exception as e:
        if settings.DEBUG:
            raise e
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


async def c_add_server(payload):
    """Create a new server.

    Args:
        payload (dict): The data required to create the server.

    Returns:
        tuple: ``(message, data)`` where ``message`` confirms creation and
        ``data`` contains the created server under the ``"results"`` key.

    Raises:
        HTTPException: If server creation fails or an unexpected error occurs.
        The original exception is re‑raised when ``settings.DEBUG`` is ``True``.
    """
    try:
        s = Server()
        res = await s.add_server(payload)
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
    """Fetch memory information for a server.

    Args:
        payload (dict): Parameters identifying the target server.

    Returns:
        tuple: ``(message, data)`` with memory details under ``"results"``.

    Raises:
        HTTPException: If memory retrieval fails or an unexpected error occurs.
    """
    try:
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
    """Fetch storage information for a server.

    Args:
        payload (dict): Parameters identifying the target server.

    Returns:
        tuple: ``(message, data)`` with storage details under ``"results"``.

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
    """Fetch port information for a server.

    Args:
        payload (dict): Parameters identifying the target server.

    Returns:
        tuple: ``(message, data)`` with port details under ``"results"``.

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
    """Fetch system information for a server.

    Args:
        payload (dict): Parameters identifying the target server.

    Returns:
        tuple: ``(message, data)`` with system details under ``"results"``.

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