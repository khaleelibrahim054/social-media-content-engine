import uuid
from collections.abc import Iterator
from datetime import time

import pytest
from sqlalchemy import Uuid, inspect, text
from sqlalchemy.exc import IntegrityError

from reels.container import Container
from reels.db.base import Base
from reels.db.models import AuditLog, Job, Page, PlanItem, PostingSlot, Reel
from reels.enums.job_status import JobStatus
from reels.enums.job_type import JobType
from reels.enums.plan_item_source import PlanItemSource
from reels.enums.reel_status import ReelStatus

NOW_SQL = "now()"


def _tables() -> Iterator[str]:
    yield from Base.metadata.tables


@pytest.mark.parametrize("table", list(_tables()))
def test_every_table_has_the_base_columns(table: str) -> None:
    columns = {c.name: c for c in Base.metadata.tables[table].columns}
    assert {"id", "created_at", "updated_at", "deleted_at"} <= columns.keys()
    assert columns["id"].primary_key and isinstance(columns["id"].type, Uuid)
    assert all(c.type.timezone for n, c in columns.items() if n.endswith("_at"))  # type: ignore[attr-defined]


async def test_every_foreign_key_is_covered_by_an_index(container: Container) -> None:
    async with container.engine.connect() as conn:
        problems = await conn.run_sync(_unindexed_foreign_keys)
    assert problems == []


def _unindexed_foreign_keys(sync_conn) -> list[str]:  # noqa: ANN001
    inspector = inspect(sync_conn)
    problems: list[str] = []
    for table in inspector.get_table_names():
        indexes = [i["column_names"] for i in inspector.get_indexes(table)]
        indexes += [u["column_names"] for u in inspector.get_unique_constraints(table)]
        for fk in inspector.get_foreign_keys(table):
            cols = fk["constrained_columns"]
            if not any(ix[: len(cols)] == cols for ix in indexes):
                problems.append(f"{table}.{cols}")
    return problems


async def _insert(container: Container, row: object) -> None:
    async with container.session_factory() as session:
        session.add(row)
        await session.commit()


def _base(clock_now) -> dict:  # noqa: ANN001
    return {"created_at": clock_now, "updated_at": clock_now}


async def test_ids_are_uuid_v7(container: Container, clock) -> None:  # noqa: ANN001
    page = Page(name="p", slug="p", **_base(clock.now()))
    await _insert(container, page)
    assert isinstance(page.id, uuid.UUID) and page.id.version == 7


async def test_check_constraints_come_from_the_limits(container: Container, clock) -> None:  # noqa: ANN001
    page = Page(name="p", slug="p2", **_base(clock.now()))
    await _insert(container, page)
    with pytest.raises(IntegrityError):
        await _insert(
            container, PostingSlot(page_id=page.id, weekday=7, local_time=time(9), **_base(clock.now()))
        )
    with pytest.raises(IntegrityError):
        await _insert(
            container,
            PlanItem(
                page_id=page.id, title="t", length_sec=1, source=PlanItemSource.OWNER, **_base(clock.now())
            ),
        )
    with pytest.raises(IntegrityError):
        await _insert(
            container,
            Reel(
                page_id=page.id,
                title="t",
                scheduled_at=clock.now(),
                current_version=1,
                approved_version=2,
                status=ReelStatus.APPROVED,
                **_base(clock.now()),
            ),
        )


async def test_a_job_dedupe_key_is_unique_only_while_active(container: Container, clock) -> None:  # noqa: ANN001
    def job(status: JobStatus) -> Job:
        return Job(
            type=JobType.GENERATE_REEL,
            status=status,
            run_after=clock.now(),
            dedupe_key="k",
            **_base(clock.now()),
        )

    await _insert(container, job(JobStatus.QUEUED))
    with pytest.raises(IntegrityError):
        await _insert(container, job(JobStatus.RUNNING))
    await _insert(container, job(JobStatus.DONE))  # finished jobs don't block a new one


async def test_unknown_enum_values_are_rejected_by_the_database(container: Container) -> None:
    async with container.session_factory() as session:
        with pytest.raises(IntegrityError):
            await session.execute(
                text(
                    "INSERT INTO audit_log (id, created_at, updated_at, actor_kind, action, data) "
                    f"VALUES (gen_random_uuid(), {NOW_SQL}, {NOW_SQL}, 'martian', 'x', '{{}}')"
                )
            )
    assert AuditLog.__tablename__ == "audit_log"
