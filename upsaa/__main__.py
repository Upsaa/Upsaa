"""Upsaa CLI entry point."""

import asyncio
import sys

import click

from .agent import UpsaaAgent
from .mcp_server import run as run_mcp


@click.group(invoke_without_command=True)
@click.pass_context
def cli(ctx):
    if ctx.invoked_subcommand is None:
        ctx.invoke(chat)


@cli.command()
def mcp():
    """Start the Upsaa MCP server (for Claude Code integration)."""
    run_mcp()


@cli.command()
def chat():
    """Interactive chat with the Upsaa agent."""
    agent = UpsaaAgent()
    click.echo("Upsaa agent ready. Type your instruction (Ctrl+C to exit).\n")
    while True:
        try:
            message = input("You: ").strip()
            if not message:
                continue
            response = asyncio.run(agent.chat(message))
            click.echo(f"Upsaa: {response}\n")
        except (KeyboardInterrupt, EOFError):
            click.echo("\nBye.")
            sys.exit(0)


if __name__ == "__main__":
    cli()
