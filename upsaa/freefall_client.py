"""Client for the Freefall brain server (Windows loopback TCP or Unix socket)."""

import asyncio
import json
import os
import sys
from pathlib import Path

from .config import get_settings


def _socket_path(port: int) -> Path:
    if sys.platform == "win32":
        return Path(os.environ.get("TEMP", "C:/Temp")) / f"freefall-{port}.json"
    return Path(f"/tmp/freefall-{port}.sock")


class FreefallClient:
    """Thin async client that talks to a running Freefall brain process."""

    def __init__(self, port: int | None = None):
        self.port = port or get_settings().freefall_port

    async def _call(self, op: str, **kwargs) -> dict:
        path = _socket_path(self.port)
        if sys.platform == "win32":
            endpoint = json.loads(path.read_text(encoding="utf-8"))
            reader, writer = await asyncio.open_connection("127.0.0.1", int(endpoint["port"]))
            token = endpoint.get("token")
        else:
            reader, writer = await asyncio.open_unix_connection(str(path))
            token = None

        request = {"op": op, **kwargs}
        if token:
            request["token"] = token
        try:
            writer.write(json.dumps(request).encode() + b"\n")
            await writer.drain()
            response = json.loads(await reader.readline())
        finally:
            writer.close()

        if "error" in response:
            raise RuntimeError(response["error"])
        return response.get("value", response)

    async def observe(self) -> dict:
        """Capture current screen state."""
        return await self._call("observe")

    async def run_task(self, text: str, mode: str = "background", provider: str | None = None) -> dict:
        """Start a task. Returns {task_id}."""
        return await self._call("run_task", text=text, mode=mode, provider=provider)

    async def task_status(self, task_id: int) -> dict:
        """Poll task status by id."""
        return await self._call("task_status", id=task_id)

    async def tasks(self) -> list[dict]:
        """List all tasks in this session."""
        return await self._call("tasks")

    async def stop(self) -> dict:
        """Cancel current task."""
        return await self._call("stop")

    async def set_mode(self, mode: str) -> dict:
        """Set agent mode: dry-run | background | drive | guide."""
        return await self._call("set_mode", mode=mode)

    async def act(self, lines: list[str]) -> list[str]:
        """Execute command lines directly through Freefall safety layer."""
        return await self._call("act", lines=lines)
