"""controllers/template.py
================================

Controller layer for template related operations.

This module provides asynchronous controller functions that interact with the
:class:`src.template.Template` service class. Each controller handles exceptions
and translates unexpected errors into appropriate HTTP responses when the
application is not running in debug mode.

The functions return a tuple consisting of a human‑readable message and a data
dictionary containing the results of the operation.
"""

from typing import Any, Dict, Tuple

from fastapi import HTTPException, status
from config import settings
from src.template import Template


async def c_get_templates() -> Tuple[str, Dict[str, Any]]:
    """Retrieve all available templates.

    Returns:
        tuple: A pair where the first element is a success message (str) and the
        second element is a dictionary with a ``results`` key containing the
        list of templates.

    Raises:
        HTTPException: If an unexpected error occurs and the application is not
        running in debug mode. The exception uses status code 500 and includes
        the original error message in the ``detail`` field.
    """
    try:
        res = Template().get_templates()

        message = "Fetched templates successfully"
        data = {"results": res}

        return message, data
    except Exception as e:
        if settings.DEBUG:
            raise e
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


async def c_get_template(template: str) -> Tuple[str, Dict[str, Any]]:
    """Retrieve a specific template by name.

    Args:
        template: The identifier or name of the template to fetch.

    Returns:
        tuple: A pair where the first element is a success message (str) and the
        second element is a dictionary with a ``results`` key containing the
        requested template data.

    Raises:
        HTTPException: If an unexpected error occurs and the application is not
        running in debug mode. The exception uses status code 500 and includes
        the original error message in the ``detail`` field.
    """
    try:
        res = Template().get_template(template)

        message = "Fetched template successfully"
        data = {"results": res}

        return message, data
    except Exception as e:
        if settings.DEBUG:
            raise e
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


async def c_generate_deploy_docker_template(payload: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
    """Generate a Docker deployment template based on the provided payload.

    Args:
        payload: A dictionary containing the data required to generate the
            deployment template.

    Returns:
        tuple: A pair where the first element is a success message (str) and the
        second element is a dictionary with a ``results`` key containing the
        generated template.

    Raises:
        HTTPException: If an unexpected error occurs and the application is not
        running in debug mode. The exception uses status code 500 and includes
        the original error message in the ``detail`` field.
    """
    try:
        res = Template().generate_deploy_docker_template(payload)

        message = "Deploy via docker template generated successfully"
        data = {"results": res}

        return message, data
    except Exception as e:
        if settings.DEBUG:
            raise e
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


async def c_generate_install_bash_template(payload: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
    """Generate a Bash installation script template.

    Args:
        payload: A dictionary containing the data required to generate the
            installation script.

    Returns:
        tuple: A pair where the first element is a success message (str) and the
        second element is a dictionary with a ``results`` key containing the
        generated Bash script.

    Raises:
        HTTPException: If an unexpected error occurs and the application is not
        running in debug mode. The exception uses status code 500 and includes
        the original error message in the ``detail`` field.
    """
    try:
        res = Template().generate_install_bash_template(payload)

        message = "Bash install template generated successfully"
        data = {"results": res}

        return message, data
    except Exception as e:
        if settings.DEBUG:
            raise e
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


async def c_generate_dockerfile_node_template(payload: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
    """Generate a Dockerfile template for a Node.js application.

    Args:
        payload: A dictionary containing the data required to generate the
            Dockerfile.

    Returns:
        tuple: A pair where the first element is a success message (str) and the
        second element is a dictionary with a ``results`` key containing the
        generated Dockerfile content.

    Raises:
        HTTPException: If an unexpected error occurs and the application is not
        running in debug mode. The exception uses status code 500 and includes
        the original error message in the ``detail`` field.
    """
    try:
        res = Template().generate_dockerfile_node_template(payload)

        message = "Dockerfile Node template generated successfully"
        data = {"results": res}

        return message, data
    except Exception as e:
        if settings.DEBUG:
            raise e
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )