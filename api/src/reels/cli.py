"""Command line: `reels create-admin` and `reels seed-scenarios` (worker, scheduler, bot come later)."""

import asyncio
from collections.abc import Awaitable, Callable
from typing import Annotated

import typer

from reels.clock import SystemClock
from reels.config import get_settings
from reels.container import Container
from reels.messages import message_for
from reels.result import Err

app = typer.Typer(no_args_is_help=True, add_completion=False)


def _run[T](work: Callable[[Container], Awaitable[T]]) -> T:
    async def main() -> T:
        container = Container(get_settings(), SystemClock())
        try:
            return await work(container)
        finally:
            await container.close()

    return asyncio.run(main())


@app.command("create-admin")
def create_admin(
    email: str,
    name: Annotated[str, typer.Option(help="Display name")] = "Owner",
    password: Annotated[str, typer.Option(prompt=True, hide_input=True, confirmation_prompt=True)] = "",
) -> None:
    """Create an active user holding the Owner role."""

    async def work(container: Container) -> None:
        await container.role_service().ensure_system_roles()
        result = await container.user_service().create_owner(email, name, password)
        if isinstance(result, Err):
            typer.echo(message_for(result.error_key), err=True)
            raise typer.Exit(1)
        typer.echo(f"Created owner {result.value.email}")

    _run(work)


@app.command("seed-scenarios")
def seed_scenarios() -> None:
    """Create demo data ([Claude QA] page, plan, reels in every status). Refuses on a server."""

    async def work(container: Container) -> None:
        result = await container.scenario_service().seed()
        if isinstance(result, Err):
            typer.echo(message_for(result.error_key), err=True)
            raise typer.Exit(1)
        summary = result.value
        state = "Created" if summary.created else "Already present"
        counts = f"{summary.slots} slots, {summary.plan_items} plan items, {summary.reels} reels"
        typer.echo(f"{state}: page {summary.page_id}, {counts}")
        typer.echo(f"Demo reviewer: {summary.reviewer_email}")

    _run(work)
