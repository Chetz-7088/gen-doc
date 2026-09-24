"""controllers.gpt
~~~~~~~~~~~~~~~~~

Controller module for handling GPT generation requests.

Provides an asynchronous endpoint function that delegates the generation
task to the :class:`src.gpt.Gpt` service and formats the response.
"""

from fastapi import HTTPException, status
from config import settings
from src.gpt import Gpt


async def c_generate(payload):
    """Generate a response using the GPT service.

    Args:
        payload: The input data required by :meth:`src.gpt.Gpt.generate`.
            The exact type depends on the implementation of the GPT service.

    Returns:
        tuple: A pair ``(message, data)`` where ``message`` is a success
        string and ``data`` is a dictionary containing the generated results
        under the ``"results"`` key.

    Raises:
        HTTPException: Propagates a 500 Internal Server Error with the
        exception detail when ``settings.DEBUG`` is ``False``.
        Exception: Re‑raises the original exception when ``settings.DEBUG`` is
        ``True`` to aid debugging.
    """
    try:
        # Delegate the generation to the GPT service.
        res = Gpt().generate(payload)

        # Prepare a user‑friendly response.
        message = "Response generated successfully"
        data = {"results": res}

        return message, data
    except Exception as e:
        # In debug mode, surface the original exception for easier troubleshooting.
        if settings.DEBUG:
            raise e
        # In production, hide internal details behind a generic HTTP error.
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )