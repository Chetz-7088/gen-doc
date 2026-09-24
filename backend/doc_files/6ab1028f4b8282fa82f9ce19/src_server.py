"""Server management module.

This module provides functionality to interact with remote servers via SSH and
to persist server metadata using the asynchronous database interface defined in
``db``. It defines a Pydantic model for server payload validation and a
``Server`` class that encapsulates SSH operations as well as CRUD interactions
with the underlying data store.
"""

import paramiko
from config import settings
from logger import get_logger
from pydantic import BaseModel
from db import db

logger = get_logger(__name__)


class ServerPayload(BaseModel):
    """Pydantic model representing the required data to connect to a server.

    Attributes:
        ip: IP address or hostname of the target server.
        user: Username for SSH authentication.
        password: Password for SSH authentication.
    """

    ip: str
    user: str
    password: str


class Server:
    """Encapsulates SSH interactions and server metadata persistence.

    The class maintains a single ``paramiko.SSHClient`` instance that is reused
    for each remote command execution. All SSH connections are closed after the
    command completes to avoid resource leaks.
    """

    def __init__(self) -> None:
        """Initialize the ``Server`` instance.

        Sets up the internal ``paramiko.SSHClient`` and configures it to
        automatically add unknown host keys.

        Raises:
            Any exception raised by ``paramiko`` during client initialization.
        """
        logger.info("Creating Server class object")
        self.ssh = paramiko.SSHClient()
        self.ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())

    async def add_server(self, payload: ServerPayload):
        """Add a new server record to the database.

        The method first checks whether a server with the same ``user`` and ``ip``
        already exists. If it does, ``None`` is returned. Otherwise a new record
        is created and the generated identifier is returned as a string.

        Args:
            payload: Validated server information.

        Returns:
            The string representation of the newly created server ID, or ``None``
            if the server already exists or creation fails.

        Raises:
            Exception: Propagates any exception raised by the database layer.
        """
        logger.info(f"Adding server {payload}")
        try:
            server_exists = await db.get_server(
                {"user": payload.user, "ip": payload.ip}
            )

            if server_exists:
                return None

            id = await db.create_server(payload=payload.model_dump())
            if not id:
                return None

            res = str(id)

            return res
        except Exception as e:
            raise e

    async def get_servers(self):
        """Retrieve all server records from the database.

        Returns:
            A list (or other collection) containing server records as returned by
            ``db.get_servers``.

        Raises:
            Exception: Propagates any exception raised by the database layer.
        """
        logger.info("Fetching servers")
        try:
            res = await db.get_servers({})

            return res
        except Exception as e:
            raise e

    def get_memory(self, payload: ServerPayload):
        """Execute ``free -h`` on the remote server to obtain memory usage.

        Args:
            payload: Connection details for the target server.

        Returns:
            The command output as a string, or ``None`` if an error occurs.

        Raises:
            Exception: Propagates any exception raised during SSH communication.
        """
        logger.info(f"Getting memory from {payload}")
        try:
            self.ssh.connect(
                hostname=payload.ip,
                port=settings.SSH_PORT,
                username=payload.user,
                password=payload.password,
                timeout=10,
            )

            stdin, stdout, stderr = self.ssh.exec_command("free -h")

            output = stdout.read().decode()
            error = stderr.read().decode()

            if error:
                return None

            return output
        except Exception as e:
            raise e
        finally:
            self.ssh.close()

    def get_storage(self, payload: ServerPayload):
        """Execute ``df -h`` on the remote server to obtain storage usage.

        Args:
            payload: Connection details for the target server.

        Returns:
            The command output as a string, or ``None`` if an error occurs.

        Raises:
            Exception: Propagates any exception raised during SSH communication.
        """
        logger.info(f"Getting storage from {payload}")
        try:
            self.ssh.connect(
                hostname=payload.ip,
                port=settings.SSH_PORT,
                username=payload.user,
                password=payload.password,
                timeout=10,
            )

            stdin, stdout, stderr = self.ssh.exec_command("df -h")

            output = stdout.read().decode()
            error = stderr.read().decode()

            if error:
                return None

            return output
        except Exception as e:
            raise e
        finally:
            self.ssh.close()

    def get_ports(self, payload: ServerPayload):
        """Execute ``ss -tulnp`` on the remote server to list listening ports.

        Args:
            payload: Connection details for the target server.

        Returns:
            The command output as a string, or ``None`` if an error occurs.

        Raises:
            Exception: Propagates any exception raised during SSH communication.
        """
        logger.info(f"Getting ports from {payload}")
        try:
            self.ssh.connect(
                hostname=payload.ip,
                port=settings.SSH_PORT,
                username=payload.user,
                password=payload.password,
                timeout=10,
            )

            stdin, stdout, stderr = self.ssh.exec_command("ss -tulnp")

            output = stdout.read().decode()
            error = stderr.read().decode()

            if error:
                return None

            return output
        except Exception as e:
            raise e
        finally:
            self.ssh.close()

    def get_system(self, payload: ServerPayload):
        """Execute ``uname -a`` on the remote server to obtain system information.

        Args:
            payload: Connection details for the target server.

        Returns:
            The command output as a string, or ``None`` if an error occurs.

        Raises:
            Exception: Propagates any exception raised during SSH communication.
        """
        logger.info(f"Getting system info from {payload}")
        try:
            self.ssh.connect(
                hostname=payload.ip,
                port=settings.SSH_PORT,
                username=payload.user,
                password=payload.password,
                timeout=10,
            )

            stdin, stdout, stderr = self.ssh.exec_command("uname -a")

            output = stdout.read().decode()
            error = stderr.read().decode()

            if error:
                return None

            return output
        except Exception as e:
            raise e
        finally:
            self.ssh.close()