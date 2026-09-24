"""Template handling utilities.

This module provides classes and functions to retrieve and render Jinja2
templates used throughout the project.  It defines payload models for the
different template types and a :class:`Template` class that encapsulates the
logic for loading template files and rendering them with the supplied data.

The module relies on configuration values defined in :pymod:`config.settings`
and a logger obtained from :pymod:`logger`.
"""

import os
from typing import Optional, Dict, Any

from pydantic import BaseModel
from jinja2 import Environment, FileSystemLoader

from config import settings
from logger import get_logger

logger = get_logger(__name__)


class DeployDockerTemplatePayload(BaseModel):
    """Payload for the *deploy docker* template.

    Attributes:
        branch: Git branch to checkout. Defaults to ``"master"``.
        runner: GitHub Actions runner label. Defaults to ``"ubuntu-latest"``.
        image: Docker image name (required).
        type: Deployment type (required).
        host_port: Port on the host machine (required).
        container_port: Port inside the container (required).
    """

    branch: Optional[str] = "master"
    runner: Optional[str] = "ubuntu-latest"
    image: str
    type: str
    host_port: int
    container_port: int


class InstallBashTemplatePayload(BaseModel):
    """Payload for the *install bash* script template.

    Attributes:
        ip: Target IP address. Defaults to ``"10.254.53.46"``.
        port: Port number to use (required).
        service: Name of the service to install (required).
    """

    ip: Optional[str] = "10.254.53.46"
    port: int
    service: str


class DockerfileNodeTemplatePayload(BaseModel):
    """Payload for the *Dockerfile for Node* template.

    Attributes:
        image: Base Docker image. Defaults to ``"node:20.19.4"``.
        port: Port that the Node application will expose (required).
    """

    image: Optional[str] = "node:20.19.4"
    port: int


class Template:
    """Utility class for retrieving and rendering Jinja2 templates.

    The class does not maintain any mutable state; it only provides helper
    methods that read configuration, load template files and render them with
    the supplied payload data.
    """

    def __init__(self) -> None:
        """Create a :class:`Template` instance."""
        logger.info("Creating Template class object")

    def get_templates(self) -> Dict[str, Any]:
        """Return a dictionary containing all available template identifiers.

        Returns:
            A dictionary with a single key ``"templates"`` whose value is a list
            of template identifiers defined in :data:`settings.TEMPLATES`.

        Raises:
            RuntimeError: If no templates are defined in the configuration.
        """
        logger.info("Fetching templates")
        try:
            res = settings.TEMPLATES
            if not res:
                raise RuntimeError("No templates found in configuration")

            # Convert mapping keys to a list for JSON‑serialisable output
            data = {"templates": list(res)}
            return data
        except Exception as e:
            logger.exception("Failed to fetch templates")
            raise e

    def get_template(self, template: str) -> Dict[str, str]:
        """Retrieve the raw content of a specific template file.

        Args:
            template: The identifier of the template to fetch (e.g. ``"DEPLOY_DOCKER"``).

        Returns:
            A dictionary with:
                - ``"output"``: The raw template text.
                - ``"filename"``: The template filename without the ``.j2`` suffix.

        Raises:
            KeyError: If the requested template identifier does not exist.
            FileNotFoundError: If the underlying template file cannot be read.
        """
        logger.info("Fetching template for %s", template)
        try:
            file = settings.TEMPLATES.get(template)
            if not file:
                raise KeyError(f"{template} does not exist in configuration")

            file_path = os.path.join(settings.TEMPLATES_DIR, file)

            with open(file_path, "r", encoding="utf-8") as f:
                raw_content = f.read()

            filename = file.split(".j2", 1)[0]

            return {"output": raw_content, "filename": filename}
        except Exception as e:
            logger.exception("Failed to fetch template %s", template)
            raise e

    def generate_deploy_docker_template(
        self, payload: DeployDockerTemplatePayload
    ) -> Dict[str, str]:
        """Render the *deploy docker* template with the supplied payload.

        Args:
            payload: An instance of :class:`DeployDockerTemplatePayload` containing
                the data required by the template.

        Returns:
            A dictionary with:
                - ``"output"``: Rendered template content.
                - ``"filename"``: Target filename (template name without ``.j2``).

        Raises:
            RuntimeError: If the template cannot be rendered.
        """
        logger.info("Generating template for deploying via docker %s", payload)
        try:
            file = settings.TEMPLATES["DEPLOY_DOCKER"]
            env = Environment(loader=FileSystemLoader(settings.TEMPLATES_DIR))

            template = env.get_template(file)
            rendered = template.render(
                branch=payload.branch,
                runner=payload.runner,
                image=payload.image,
                type=payload.type,
                host_port=payload.host_port,
                container_port=payload.container_port,
            )

            filename = file[:-3]  # strip ".j2"
            return {"output": rendered, "filename": filename}
        except Exception as e:
            logger.exception("Failed to generate deploy docker template")
            raise e

    def generate_install_bash_template(
        self, payload: InstallBashTemplatePayload
    ) -> Dict[str, str]:
        """Render the *install bash* script template with the supplied payload.

        Args:
            payload: An instance of :class:`InstallBashTemplatePayload`.

        Returns:
            A dictionary with rendered content and filename (without ``.j2``).

        Raises:
            RuntimeError: If rendering fails.
        """
        logger.info("Generating template for installation bash script %s", payload)
        try:
            file = settings.TEMPLATES["INSTALL_BASH"]
            env = Environment(loader=FileSystemLoader(settings.TEMPLATES_DIR))

            template = env.get_template(file)
            rendered = template.render(
                ip=payload.ip,
                port=payload.port,
                service=payload.service,
            )

            filename = file[:-3]
            return {"output": rendered, "filename": filename}
        except Exception as e:
            logger.exception("Failed to generate install bash template")
            raise e

    def generate_dockerfile_node_template(
        self, payload: DockerfileNodeTemplatePayload
    ) -> Dict[str, str]:
        """Render the *Dockerfile for Node* template with the supplied payload.

        Args:
            payload: An instance of :class:`DockerfileNodeTemplatePayload`.

        Returns:
            A dictionary containing the rendered Dockerfile content and the
            filename (template name without ``.j2``).

        Raises:
            RuntimeError: If the template cannot be rendered.
        """
        logger.info("Generating Dockerfile node template %s", payload)
        try:
            # The key name is assumed to be "DOCKERFILE_NODE" in the settings.
            file = settings.TEMPLATES["DOCKERFILE_NODE"]
            env = Environment(loader=FileSystemLoader(settings.TEMPLATES_DIR))

            template = env.get_template(file)
            rendered = template.render(
                image=payload.image,
                port=payload.port,
            )

            filename = file[:-3]  # strip ".j2"
            return {"output": rendered, "filename": filename}
        except Exception as e:
            logger.exception("Failed to generate Dockerfile node template")
            raise e