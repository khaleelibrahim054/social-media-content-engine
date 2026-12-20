import asyncpg
import pytest
from sqlalchemy.engine import make_url

from reels.config import Settings
from reels.constants.audit_actions import AuditAction
from reels.container import Container
from reels.dtos.audit import AuditFilter, NewAuditEntry
from reels.enums.actor_kind import ActorKind
from reels.repositories.audit_repository import AuditRepository
from reels.result import Err, Ok
from tests.support.factories import actor_with, full_actor, make_user


async def test_audit_repository_has_no_update_or_delete() -> None:
    public = {n for n in dir(AuditRepository) if not n.startswith("_")}
    assert public == {"add", "count", "search"}


async def _raw(settings: Settings) -> asyncpg.Connection:
    url = make_url(settings.test_database_url)
    return await asyncpg.connect(
        host=url.host, port=url.port, user=url.username, password=url.password, database=url.database
    )


async def test_the_database_rejects_update_and_delete_of_audit_rows(
    container: Container, settings: Settings
) -> None:
    async with container.unit_of_work() as uow:
        await uow.audit.add(NewAuditEntry(actor_kind=ActorKind.SYSTEM, action="test.row"))
        await uow.commit()
    conn = await _raw(settings)
    try:
        with pytest.raises(asyncpg.PostgresError, match="append-only"):
            await conn.execute("UPDATE audit_log SET action = 'tampered'")
        with pytest.raises(asyncpg.PostgresError, match="append-only"):
            await conn.execute("DELETE FROM audit_log")
        assert await conn.fetchval("SELECT count(*) FROM audit_log WHERE action = 'test.row'") == 1
    finally:
        await conn.close()


async def test_secrets_are_redacted_before_they_are_stored(container: Container) -> None:
    async with container.unit_of_work() as uow:
        await uow.audit.add(
            NewAuditEntry(
                actor_kind=ActorKind.SYSTEM, action="test.secret", data={"password": "hunter2", "ok": 1}
            )
        )
        await uow.commit()
    page = await container.audit_service().search(AuditFilter(action="test.secret"))
    assert page.items[0].data == {"password": "[redacted]", "ok": 1}


async def test_a_failed_transaction_leaves_no_audit_row(container: Container) -> None:
    with pytest.raises(RuntimeError):
        async with container.unit_of_work() as uow:
            await uow.audit.add(NewAuditEntry(actor_kind=ActorKind.SYSTEM, action="test.rolled_back"))
            raise RuntimeError("boom")
    assert (await container.audit_service().search(AuditFilter(action="test.rolled_back"))).total == 0


async def test_search_filters_and_paging(container: Container) -> None:
    admin = await make_user(container)
    for _ in range(3):
        await container.user_service().issue_reset_link(full_actor(admin), admin.id)
    flt = AuditFilter(action=AuditAction.USER_RESET_LINK_ISSUED.value, limit=2)
    page = await container.audit_service().search(flt)
    assert page.total == 3 and len(page.items) == 2
    by_actor = await container.audit_service().search(AuditFilter(actor_user_id=admin.id))
    assert by_actor.total == 3 and by_actor.items[0].actor_name == admin_name(admin)


def admin_name(user) -> str:  # noqa: ANN001
    return user.name


async def test_csv_export_has_bom_neutralises_formulas_and_is_audited(container: Container) -> None:
    admin = await make_user(container)
    async with container.unit_of_work() as uow:
        await uow.audit.add(
            NewAuditEntry(
                actor_kind=ActorKind.SYSTEM, action="test.csv", reason='=HYPERLINK("x")', data={"k": "മലയാളം"}
            )
        )
        await uow.commit()
    result = await container.audit_service().export_csv(full_actor(admin), AuditFilter(action="test.csv"))
    assert isinstance(result, Ok)
    text = result.value.decode("utf-8")
    assert text.startswith("\ufeff")
    assert "'=HYPERLINK" in text and "മലയാളം" in text
    assert (
        await container.audit_service().search(AuditFilter(action=AuditAction.AUDIT_EXPORTED.value))
    ).total == 1


async def test_export_needs_the_audit_permission(container: Container) -> None:
    user = await make_user(container)
    assert await container.audit_service().export_csv(actor_with(user), AuditFilter()) == Err(
        "auth.forbidden"
    )
