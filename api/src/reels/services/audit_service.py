import csv
import io

from reels.auth.actor import Actor
from reels.constants.audit_actions import AuditAction
from reels.constants.limits import AUDIT_EXPORT_MAX_ROWS, PAGE_SIZE_MAX
from reels.constants.permissions import Permission
from reels.dtos.audit import AuditEntryDto, AuditFilter, AuditPageDto
from reels.repositories.unit_of_work import UnitOfWorkFactory
from reels.result import Err, Ok, Result
from reels.services.audit_entries import audit_entry

CSV_BOM = "\ufeff"
CSV_COLUMNS = ("time", "actor", "actor_kind", "action", "entity_type", "entity_id", "reason", "data")
FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def _cell(value: object) -> str:
    """Neutralises spreadsheet formula injection in exported text."""
    text = "" if value is None else str(value)
    return f"'{text}" if text.startswith(FORMULA_PREFIXES) else text


def _row(entry: AuditEntryDto) -> list[str]:
    return [
        entry.created_at.isoformat(),
        _cell(entry.actor_name or ""),
        entry.actor_kind.value,
        entry.action,
        _cell(entry.entity_type),
        _cell(entry.entity_id),
        _cell(entry.reason),
        _cell(entry.data or ""),
    ]


class AuditService:
    def __init__(self, uow_factory: UnitOfWorkFactory) -> None:
        self._uow = uow_factory

    async def search(self, f: AuditFilter) -> AuditPageDto:
        async with self._uow() as uow:
            return AuditPageDto(items=await uow.audit.search(f), total=await uow.audit.count(f))

    async def export_csv(self, actor: Actor, f: AuditFilter) -> Result[bytes]:
        """The filtered log as UTF-8 CSV with a BOM (Excel reads Malayalam). The export itself is audited."""
        if not actor.can(Permission.AUDIT_VIEW):
            return Err("auth.forbidden")
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(CSV_COLUMNS)
        rows = 0
        async with self._uow() as uow:
            offset = 0
            while rows < AUDIT_EXPORT_MAX_ROWS:
                page = await uow.audit.search(f.model_copy(update={"limit": PAGE_SIZE_MAX, "offset": offset}))
                for entry in page:
                    writer.writerow(_row(entry))
                rows += len(page)
                if len(page) < PAGE_SIZE_MAX:
                    break
                offset += PAGE_SIZE_MAX
            await uow.audit.add(audit_entry(actor, AuditAction.AUDIT_EXPORTED, data={"rows": rows}))
            await uow.commit()
        return Ok((CSV_BOM + out.getvalue()).encode("utf-8"))
