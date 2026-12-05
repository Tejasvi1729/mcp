"""Manage the local Qdrant container through the installed Docker CLI."""

from __future__ import annotations

import shutil
import subprocess
import time
from urllib.error import URLError
from urllib.request import urlopen


class DockerLifecycleError(RuntimeError):
    """Raised when Docker or the local Qdrant container cannot be managed."""


class QdrantContainer:
    CONTAINER_NAME = "qdrant"
    VOLUME_NAME = "qdrant_data"
    IMAGE = "qdrant/qdrant:v1.20.0"

    def __init__(self, *, quiet: bool = False) -> None:
        self.quiet = quiet
        self.docker = shutil.which("docker")
        if self.docker is None:
            raise DockerLifecycleError(
                "Docker CLI was not found. Install Docker Desktop and ensure 'docker' is on PATH."
            )

    def ensure_running(self) -> bool:
        """Start or create Qdrant as needed. Return whether this call started it."""
        self._require_engine()
        inspect = self._run(
            ["container", "inspect", "--format", "{{.State.Running}}", self.CONTAINER_NAME],
            check=False,
        )
        if inspect.returncode == 0:
            if inspect.stdout.strip().lower() == "true":
                self._wait_until_ready()
                self._report("Qdrant is already running.")
                return False
            self._run(["start", self.CONTAINER_NAME])
            self._wait_until_ready()
            self._report(f"Started Qdrant container '{self.CONTAINER_NAME}'.")
            return True

        self._run(["volume", "create", self.VOLUME_NAME])
        self._run(
            [
                "run", "-d", "--name", self.CONTAINER_NAME,
                "--restart", "unless-stopped",
                "-p", "127.0.0.1:6333:6333",
                "-p", "127.0.0.1:6334:6334",
                "-v", f"{self.VOLUME_NAME}:/qdrant/storage",
                self.IMAGE,
            ]
        )
        self._wait_until_ready()
        self._report(f"Created and started Qdrant container '{self.CONTAINER_NAME}'.")
        return True

    def stop(self) -> bool:
        """Stop Qdrant if running. The named storage volume is preserved."""
        self._require_engine()
        inspect = self._run(
            ["container", "inspect", "--format", "{{.State.Running}}", self.CONTAINER_NAME],
            check=False,
        )
        if inspect.returncode != 0:
            self._report("Qdrant container does not exist; nothing to stop.")
            return False
        if inspect.stdout.strip().lower() != "true":
            self._report("Qdrant is already stopped.")
            return False
        self._run(["stop", self.CONTAINER_NAME])
        self._report(f"Stopped Qdrant. Data remains in Docker volume '{self.VOLUME_NAME}'.")
        return True

    def _report(self, message: str) -> None:
        if not self.quiet:
            print(message)

    def _require_engine(self) -> None:
        result = self._run(["info"], check=False)
        if result.returncode != 0:
            details = result.stderr.strip() or result.stdout.strip()
            raise DockerLifecycleError(
                "Docker Engine is unavailable. Start Docker Desktop and wait until it is ready."
                + (f" Details: {details}" if details else "")
            )

    @staticmethod
    def _wait_until_ready(timeout_seconds: int = 60) -> None:
        """Wait for Qdrant's readiness endpoint before opening the client."""
        deadline = time.monotonic() + timeout_seconds
        last_error: Exception | None = None
        while time.monotonic() < deadline:
            try:
                with urlopen("http://127.0.0.1:6333/readyz", timeout=2) as response:
                    if response.status == 200:
                        return
            except (OSError, URLError) as error:
                last_error = error
            time.sleep(0.5)
        details = f" Last error: {last_error}" if last_error else ""
        raise DockerLifecycleError(
            f"Qdrant did not become ready on http://127.0.0.1:6333 within {timeout_seconds} seconds.{details}"
        )

    def _run(self, arguments: list[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
        try:
            result = subprocess.run(
                [self.docker, *arguments],
                capture_output=True,
                text=True,
                check=False,
            )
        except OSError as error:
            raise DockerLifecycleError(f"Could not run Docker CLI: {error}") from error
        if check and result.returncode != 0:
            details = result.stderr.strip() or result.stdout.strip()
            raise DockerLifecycleError(
                f"Docker command failed ({' '.join(arguments)}): {details or result.returncode}"
            )
        return result

