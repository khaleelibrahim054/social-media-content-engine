import pytest
from typer.testing import CliRunner

import reels.cli as cli
from reels.config import Settings
from reels.constants.audit_actions import AuditAction
from reels.container import Container
from reels.dtos.audit import AuditFilter
from reels.enums.app_env import AppEnv
from reels.result import Ok

runner = CliRunner()


@pytest.fixture
def cli_settings(monkeypatch: pytest.MonkeyPatch, settings: Settings) -> Settings:
    monkeypatch.setattr(cli, "get_settings", lambda: settings)
    return settings


async def test_create_admin_makes_an_owner_who_can_sign_in(
    cli_settings: Settings, container: Container
) -> None:
    await container.role_service().ensure_system_roles()
    import asyncio

    result = await asyncio.to_thread(
        runner.invoke,
        cli.app,
        ["create-admin", "boss@example.test", "--name", "Boss", "--password", "a long password"],
    )
    assert result.exit_code == 0, result.output
    login = await container.auth_service().login("boss@example.test", "a long password", None, None)
    assert isinstance(login, Ok) and "users:manage" in login.value.me.permissions
    audit = await container.audit_service().search(AuditFilter(action=AuditAction.USER_CREATED.value))
    assert audit.total == 1


async def test_create_admin_refuses_a_duplicate_and_a_short_password(
    cli_settings: Settings, container: Container
) -> None:
    import asyncio

    args = ["create-admin", "boss@example.test", "--password", "a long password"]
    assert (await asyncio.to_thread(runner.invoke, cli.app, args)).exit_code == 0
    assert (await asyncio.to_thread(runner.invoke, cli.app, args)).exit_code == 1
    short = await asyncio.to_thread(
        runner.invoke, cli.app, ["create-admin", "x@example.test", "--password", "short"]
    )
    assert short.exit_code == 1


async def test_seed_scenarios_runs_locally_and_refuses_on_a_server(
    monkeypatch: pytest.MonkeyPatch, cli_settings: Settings, container: Container
) -> None:
    import asyncio

    ok = await asyncio.to_thread(runner.invoke, cli.app, ["seed-scenarios"])
    assert ok.exit_code == 0 and "Created" in ok.output
    monkeypatch.setattr(
        cli, "get_settings", lambda: cli_settings.model_copy(update={"app_env": AppEnv.PRODUCTION})
    )
    refused = await asyncio.to_thread(runner.invoke, cli.app, ["seed-scenarios"])
    assert refused.exit_code == 1


async def test_bot_refuses_to_run_without_a_live_telegram(cli_settings: Settings) -> None:
    import asyncio

    result = await asyncio.to_thread(runner.invoke, cli.app, ["bot"])
    assert result.exit_code == 1
    assert "TELEGRAM_MODE=Live" in result.output
