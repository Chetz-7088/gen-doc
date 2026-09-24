"""controllers.excel
~~~~~~~~~~~~~~~~~~~

Controller module for handling Excel file uploads and parsing within the FastAPI
application. It provides asynchronous functions that interact with the
`src.excel.Excel` service class and translate low‑level exceptions into HTTP
responses based on the application debug settings.
"""

from fastapi import HTTPException, status
from config import settings
from src.excel import Excel


async def c_upload(payload):
    """Upload an Excel file.

    This coroutine validates the uploaded file, reads its content, and forwards
    the payload to the :class:`src.excel.Excel` service for processing.

    Args:
        payload: An uploaded file object (e.g., ``UploadFile``) that provides
            ``filename`` and an async ``read`` method.

    Returns:
        tuple: A pair ``(message, data)`` where ``message`` is a success string
        and ``data`` is a dictionary containing the service result under the
        ``"results"`` key.

    Raises:
        Exception: If the file does not have a ``.xlsx`` extension or is empty.
        HTTPException: For any other error when ``settings.DEBUG`` is False,
            returning a 500 Internal Server Error with the original exception
            message as detail.
    """
    try:
        # Ensure the uploaded file is an Excel workbook with .xlsx extension.
        if not payload.filename.endswith(".xlsx"):
            return Exception("Only .xlsx files are allowed")

        # Read the entire file content asynchronously.
        content = await payload.read()
        if not content:
            raise Exception("File is empty")

        # Delegate the actual upload handling to the Excel service.
        res = Excel().upload(payload)

        message = "Excel File Uploaded successfully"
        data = {"results": res}

        return message, data
    except Exception as e:
        # In debug mode re‑raise the original exception for visibility.
        if settings.DEBUG:
            raise e
        # Otherwise convert it to a generic HTTP 500 error.
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


async def c_parse(payload):
    """Parse an Excel file's content.

    This coroutine reads the uploaded file's bytes and passes them to the
    :class:`src.excel.Excel` service for parsing.

    Args:
        payload: An uploaded file object that provides an async ``read`` method.

    Returns:
        tuple: A pair ``(message, data)`` where ``message`` indicates success and
        ``data`` contains the parsed results under the ``"results"`` key.

    Raises:
        Exception: If the uploaded file is empty.
        HTTPException: For any other error when ``settings.DEBUG`` is False,
            returning a 500 Internal Server Error with the original exception
            message as detail.
    """
    try:
        # Read the file content; an empty file is considered an error.
        content = await payload.read()
        if not content:
            raise Exception("File is empty")

        # Parse the content using the Excel service.
        res = Excel().parse(content)

        message = "Excel File parsed successfully"
        data = {"results": res}

        return message, data
    except Exception as e:
        # Propagate detailed errors in debug mode.
        if settings.DEBUG:
            raise e
        # Hide internal details from the client in production.
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )