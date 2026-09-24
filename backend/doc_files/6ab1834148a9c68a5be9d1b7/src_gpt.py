"""gpt module.

Provides a thin wrapper around the Ollama API for text generation. The
:class:`Gpt` class uses the ``requests`` library to POST a generation
request and returns the parsed JSON response. Configuration values are
read from :mod:`config.settings` and logging is performed via the
project's logger utility.
"""

from typing import Optional, Dict, Any
from pydantic import BaseModel
import requests

from config import settings
from logger import get_logger

# Initialize a module‑level logger.
logger = get_logger(__name__)


class GeneratePayload(BaseModel):
    """Payload model for a generation request.

    Attributes:
        prompt: The text prompt to be sent to the model.
        model: Optional model identifier. Defaults to the value defined in
            :data:`settings.MODEL`.
    """
    prompt: str
    model: Optional[str] = settings.MODEL


class Gpt:
    """Client for interacting with the Ollama generation endpoint."""

    def __init__(self) -> None:
        """Create a new :class:`Gpt` instance.

        The constructor reads the API base URL from the settings and stores
        a reference to the :mod:`requests` module for later use.

        Raises:
            None.
        """
        logger.info("Creating Gpt class object")
        self.url = settings.OLLAMA_API_URL
        self.client = requests

    def generate(self, payload: GeneratePayload) -> Dict[str, Any]:
        """Generate text using the configured Ollama model.

        Sends a POST request to ``{url}/generate`` with the supplied
        payload. The response is expected to be JSON and is returned as a
        dictionary.

        Args:
            payload: An instance of :class:`GeneratePayload` containing the
                prompt and optional model name.

        Returns:
            A dictionary representing the JSON response from the Ollama API.

        Raises:
            Exception: If the HTTP response status code indicates an error
                (status >= 400) or if any request/JSON parsing error occurs.
        """
        logger.info(f"Generating for {payload}")
        try:
            # Perform the POST request to the generate endpoint.
            res = self.client.post(
                f"{self.url}/generate",
                json={
                    "model": payload.model,
                    "prompt": payload.prompt,
                    "stream": False,
                },
            )

            status = res.status_code
            data = res.json()

            # Raise an exception for HTTP error responses.
            if status >= 400:
                raise Exception(data)

            logger.info(f"POST {self.url}/generate {status}")
            return data

        except Exception as e:
            # Propagate any exception to the caller.
            raise e