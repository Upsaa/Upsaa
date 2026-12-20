"""Upsaa MCP server — exposes agent capabilities to Claude Code and other MCP clients."""

import json

from mcp.server.fastmcp import FastMCP

from .agent import UpsaaAgent
from .freefall_client import FreefallClient

mcp = FastMCP("upsaa")
_agent: UpsaaAgent | None = None
_freefall: FreefallClient | None = None


def _get_agent() -> UpsaaAgent:
    global _agent
    if _agent is None:
        _agent = UpsaaAgent()
    return _agent


def _get_freefall() -> FreefallClient:
    global _freefall
    if _freefall is None:
        _freefall = FreefallClient()
    return _freefall


@mcp.tool()
async def upsaa_chat(message: str) -> str:
    """Send a message to the Upsaa agent. It can observe the screen and run automation tasks."""
    return await _get_agent().chat(message)


@mcp.tool()
async def upsaa_observe() -> str:
    """Capture the current screen state via Freefall."""
    data = await _get_freefall().observe()
    data.pop("jpeg", None)
    return json.dumps(data, indent=2)


@mcp.tool()
async def upsaa_run(instruction: str, mode: str = "dry-run") -> str:
    """Run a desktop automation task. mode: dry-run | background | drive | guide"""
    result = await _get_freefall().run_task(text=instruction, mode=mode)
    return json.dumps(result)


@mcp.tool()
async def upsaa_status(task_id: int) -> str:
    """Check status of a running Freefall task."""
    result = await _get_freefall().task_status(task_id)
    return json.dumps(result)


@mcp.tool()
async def upsaa_stop() -> str:
    """Stop the currently running Freefall task."""
    result = await _get_freefall().stop()
    return json.dumps(result)


def run():
    mcp.run()
