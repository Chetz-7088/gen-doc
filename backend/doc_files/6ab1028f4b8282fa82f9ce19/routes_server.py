"""FastAPI routes for server‑related operations.

This module defines the HTTP endpoints under the ``/server`` prefix.
Each endpoint delegates the actual business logic to a controller function
and wraps the result in a :class:`models.response.Res` response model.

Endpoints:
    * ``GET /server/`` – Retrieve a list of servers.
    * ``POST /server/`` – Add a new server.
    * ``POST /server/memory`` – Get memory information for a server.
    * ``POST /server/storage`` – Get storage information for a server.
    * ``POST /server/ports`` – Get port information for a server.
    * ``POST /server/system`` – Get system information for a server.
"""

from fastapi import APIRouter, Body

from controllers.server import (
    c_add_server,
    c_get_memory,
    c_get_ports,
    c_get_servers,
    c_get_storage,
    c_get_system,
)
from models.response import Res
from src.server import ServerPayload

# Create a router with a common prefix and tag for OpenAPI documentation.
router = APIRouter(prefix="/server", tags=["Server"])


@router.get("/", response_model=Res)
async def get_servers() -> Res:
    """Retrieve all registered servers.

    Calls the ``c_get_servers`` controller to fetch server data and returns it
    wrapped in a :class:`models.response.Res` object.

    Returns:
        Res: A response object containing a message and the list of servers.

    Raises:
        HTTPException: Propagated from the controller if an error occurs.
    """
    message, data = await c_get_servers()
    return Res(message=message, data=data)


@router.post("/", response_model=Res)
async def add_server(req: ServerPayload = Body()) -> Res:
    """Add a new server to the inventory.

    The request body must conform to :class:`src.server.ServerPayload`.

    Args:
        req (ServerPayload): The payload describing the server to add.

    Returns:
        Res: A response object containing a confirmation message and the created
        server data.

    Raises:
        HTTPException: Propagated from the controller if validation fails or the
        server cannot be created.
    """
    message, data = await c_add_server(req)
    return Res(message=message, data=data)


@router.post("/memory", response_model=Res)
async def get_memory(req: ServerPayload = Body()) -> Res:
    """Retrieve memory information for a specific server.

    Args:
        req (ServerPayload): The server identifier payload.

    Returns:
        Res: A response object containing a message and memory details.

    Raises:
        HTTPException: Propagated from the controller on lookup failure.
    """
    message, data = await c_get_memory(req)
    return Res(message=message, data=data)


@router.post("/storage", response_model=Res)
async def get_storage(req: ServerPayload = Body()) -> Res:
    """Retrieve storage information for a specific server.

    Args:
        req (ServerPayload): The server identifier payload.

    Returns:
        Res: A response object containing a message and storage details.

    Raises:
        HTTPException: Propagated from the controller on lookup failure.
    """
    message, data = await c_get_storage(req)
    return Res(message=message, data=data)


@router.post("/ports", response_model=Res)
async def get_ports(req: ServerPayload = Body()) -> Res:
    """Retrieve port information for a specific server.

    Args:
        req (ServerPayload): The server identifier payload.

    Returns:
        Res: A response object containing a message and port details.

    Raises:
        HTTPException: Propagated from the controller on lookup failure.
    """
    message, data = await c_get_ports(req)
    return Res(message=message, data=data)


@router.post("/system", response_model=Res)
async def get_system(req: ServerPayload = Body()) -> Res:
    """Retrieve system information for a specific server.

    Args:
        req (ServerPayload): The server identifier payload.

    Returns:
        Res: A response object containing a message and system details.

    Raises:
        HTTPException: Propagated from the controller on lookup failure.
    """
    message, data = await c_get_system(req)
    return Res(message=message, data=data)