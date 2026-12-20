"""Upsaa agent: Claude + Freefall tools for autonomous desktop automation."""

import asyncio
import json

import anthropic

from .config import get_settings
from .freefall_client import FreefallClient

SYSTEM_PROMPT = """You are Upsaa, an AI desktop automation agent.
You can observe the user's screen and perform actions through Freefall.

Available tools let you:
- Observe the current screen state (screenshot + UI metadata)
- Run multi-step automation tasks
- Check task progress
- Stop running tasks
- Switch between modes (dry-run, background, drive, guide)

Always prefer dry-run first unless the user explicitly confirms.
Explain what you are about to do before doing it."""


class UpsaaAgent:
    def __init__(self):
        cfg = get_settings()
        self.client = anthropic.Anthropic(api_key=cfg.anthropic_api_key)
        self.freefall = FreefallClient()
        self.model = "claude-sonnet-4-6"

    def _tools(self) -> list[dict]:
        return [
            {
                "name": "observe_screen",
                "description": "Capture current screen state: screenshot, active app, UI elements.",
                "input_schema": {"type": "object", "properties": {}, "required": []},
            },
            {
                "name": "run_task",
                "description": "Run a desktop automation task via Freefall.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "instruction": {"type": "string", "description": "Natural language instruction"},
                        "mode": {
                            "type": "string",
                            "enum": ["dry-run", "background", "drive", "guide"],
                            "description": "Execution mode. Use dry-run by default.",
                        },
                    },
                    "required": ["instruction"],
                },
            },
            {
                "name": "task_status",
                "description": "Check the status of a running task.",
                "input_schema": {
                    "type": "object",
                    "properties": {"task_id": {"type": "integer"}},
                    "required": ["task_id"],
                },
            },
            {
                "name": "stop_task",
                "description": "Cancel the current running task.",
                "input_schema": {"type": "object", "properties": {}, "required": []},
            },
        ]

    async def _handle_tool(self, name: str, inputs: dict) -> str:
        if name == "observe_screen":
            data = await self.freefall.observe()
            jpeg = data.pop("jpeg", None)
            result = json.dumps(data, indent=2)
            if jpeg:
                result += f"\n[Screenshot captured: {len(jpeg)} bytes]"
            return result
        elif name == "run_task":
            result = await self.freefall.run_task(
                text=inputs["instruction"],
                mode=inputs.get("mode", "dry-run"),
            )
            return json.dumps(result)
        elif name == "task_status":
            result = await self.freefall.task_status(inputs["task_id"])
            return json.dumps(result)
        elif name == "stop_task":
            result = await self.freefall.stop()
            return json.dumps(result)
        return f"Unknown tool: {name}"

    async def chat(self, user_message: str) -> str:
        messages = [{"role": "user", "content": user_message}]

        while True:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=4096,
                system=SYSTEM_PROMPT,
                tools=self._tools(),
                messages=messages,
            )

            if response.stop_reason == "end_turn":
                return next(
                    (b.text for b in response.content if hasattr(b, "text")), ""
                )

            if response.stop_reason == "tool_use":
                messages.append({"role": "assistant", "content": response.content})
                tool_results = []
                for block in response.content:
                    if block.type == "tool_use":
                        result = await self._handle_tool(block.name, block.input)
                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": result,
                        })
                messages.append({"role": "user", "content": tool_results})
            else:
                break

        return ""
