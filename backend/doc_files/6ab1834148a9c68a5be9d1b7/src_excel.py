"""Excel utility module.

Provides the :class:`Excel` class for handling Excel file uploads and parsing.
The class uses configuration settings and a logger defined elsewhere in the
project.
"""

import io
import os
import shutil
from typing import Any, Dict, List

import pandas as pd

from config import settings
from logger import get_logger

logger = get_logger(__name__)


class Excel:
    """Utility class for uploading and parsing Excel files."""

    def __init__(self) -> None:
        """Initialize the ``Excel`` helper.

        Logs the creation of the class instance.
        """
        logger.info("Creating Excel class object")

    def upload(self, payload: Any) -> str:
        """Save an uploaded Excel file to the configured upload directory.

        The ``payload`` object is expected to have ``filename`` (str) and ``file``
        (binary file‑like) attributes, as provided by typical web frameworks.

        Args:
            payload: An object containing the uploaded file data.

        Returns:
            The public URL where the uploaded file can be accessed.

        Raises:
            Exception: Propagates any exception raised during file handling.
        """
        logger.info("Uploading excel")
        try:
            # Determine the full path where the file will be stored.
            file_path = os.path.join(settings.UPLOAD_DIR, payload.filename)

            # Write the uploaded binary stream to disk.
            with open(file_path, "wb") as f:
                shutil.copyfileobj(payload.file, f)

            # Return the URL that points to the uploaded file.
            return f"{settings.OFFICE_URL}{payload.filename}"
        except Exception as e:
            # Re‑raise the original exception for upstream handling.
            raise e

    def parse(self, payload: bytes) -> Dict[str, List[Dict[str, Any]]]:
        """Parse an Excel file from a bytes payload into a dictionary of records.

        Each sheet in the workbook becomes a key in the returned dictionary,
        with the value being a list of row dictionaries (records).

        Args:
            payload: The raw bytes of an Excel file.

        Returns:
            A mapping from sheet names to a list of row dictionaries.

        Raises:
            Exception: Propagates any exception raised during parsing.
        """
        logger.info("Parsing excel payload")
        try:
            # Load the workbook from the in‑memory bytes buffer.
            file = pd.ExcelFile(io.BytesIO(payload))

            # Convert each sheet to a list of dictionaries.
            sheets = {
                sheet_name: pd.read_excel(file, sheet_name=sheet_name).to_dict(
                    orient="records"
                )
                for sheet_name in file.sheet_names
            }

            return sheets
        except Exception as e:
            # Re‑raise the original exception for upstream handling.
            raise e