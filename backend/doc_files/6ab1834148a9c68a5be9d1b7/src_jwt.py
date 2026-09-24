"""jwt module.

Provides utilities for decoding JSON Web Tokens (JWT) using the
`pyjwt` library. The module defines a Pydantic model for the payload
required to decode a token and a thin wrapper class that logs actions
and delegates the actual decoding to `jwt.decode`.
"""

from typing import List, Dict, Any
from pydantic import BaseModel
import jwt

from logger import get_logger

# Initialize a logger for this module.
logger = get_logger(__name__)


class JwtPayload(BaseModel):
    """Model representing the data required to decode a JWT.

    Attributes:
        token: The JWT string to be decoded.
        secret: The secret key (or public key) used for verification.
        algorithms: A list of allowed algorithms for decoding, e.g. ["HS256"].
    """

    token: str
    secret: str
    algorithms: List[str]


class Jwt:
    """Utility class for JWT operations with integrated logging."""

    def __init__(self) -> None:
        """Create a new ``Jwt`` instance.

        Logs the creation of the object for debugging/tracing purposes.
        """
        logger.info("Creating Jwt class object")

    def decode(self, payload: JwtPayload) -> Dict[str, Any]:
        """Decode a JWT using the supplied payload information.

        Args:
            payload: An instance of :class:`JwtPayload` containing the token,
                secret, and allowed algorithms.

        Returns:
            A dictionary representing the decoded JWT claims.

        Raises:
            Exception: Propagates any exception raised by ``jwt.decode``,
                such as ``jwt.ExpiredSignatureError`` or ``jwt.InvalidTokenError``.
        """
        logger.info(f"Decoding jwt {payload}")
        try:
            # Delegate the actual decoding to the pyjwt library.
            res = jwt.decode(
                payload.token, payload.secret, algorithms=payload.algorithms
            )
            return res
        except Exception as e:
            # Re‑raise the original exception after logging (if needed).
            raise e