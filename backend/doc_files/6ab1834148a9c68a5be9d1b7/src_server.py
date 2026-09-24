"""Server module providing SSH interactions and database operations.

This module defines data models and a `Server` class that can add server
records to a database, retrieve stored servers, and execute remote commands
over SSH to obtain memory, storage, and open ports information.
"""

import paramiko
from config import settings
from logger import get_logger
from pydantic import BaseModel
from db import db

logger = get_logger(__name__)


class ServerPayload(BaseModel):
    """Payload model representing SSH connection credentials.

    Attributes:
        ip: IP address of the target server.
        user: Username for SSH authentication.
        password: Password for SSH authentication.
    """

    ip: str
    user: str
    password: str


class Server:
    """Encapsulates SSH client handling and server‑related database actions."""

    def __init__(self) -> None:
        """Initialize the Server instance and configure the SSH client.

        The SSH client is set to automatically add unknown host keys.
        """
        logger.info("Creating Server class object")
        self.ssh = paramiko.SSHClient()
        self.ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())

    async def add_server(self, payload: ServerPayload):
        """Add a new server record to the database.

        Args:
            payload: A `ServerPayload` instance containing server credentials.

        Returns:
            The string representation of the newly created server ID, or
            ``None`` if the server already exists or creation fails.

        Raises:
            Exception: Propagates any unexpected exception raised during the
                database operations.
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
        """Retrieve all stored server records from the database.

        Returns:
            The result of ``db.get_servers`` which is expected to be a list or
            collection of server entries.

        Raises:
            Exception: Propagates any unexpected exception raised during the
                database query.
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
            payload: SSH connection details encapsulated in a `ServerPayload`.

        Returns:
            The command output as a string, or ``None`` if an error occurs.

        Raises:
            Exception: Propagates any unexpected exception raised during SSH
                connection or command execution.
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
        """Execute ``df -h`` on the remote server to obtain storage information.

        Args:
            payload: SSH connection details encapsulated in a `ServerPayload`.

        Returns:
            The command output as a string, or ``None`` if an error occurs.

        Raises:
            Exception: Propagates any unexpected exception raised during SSH
                connection or command execution.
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
            payload: SSH connection details encapsulated in a `ServerPayload`.

        Returns:
            The command output as a string, or ``None`` if an error occurs.

        Raises:
            Exception: Propagates any unexpected exception raised during SSH
                connection or command execution.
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