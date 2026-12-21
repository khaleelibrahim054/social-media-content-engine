from reels.auth.actor import Actor
from reels.clock_protocol import Clock
from reels.constants.audit_actions import AuditAction, AuditEntity
from reels.constants.permissions import Permission
from reels.domain.runtime_settings import RuntimeSettings, key_of, merge, validate_changes
from reels.dtos.runtime_settings import RuntimeSettingsDto, RuntimeSettingsUpdateDto
from reels.repositories.unit_of_work import UnitOfWorkFactory
from reels.result import Err, Ok, Result
from reels.services.audit_entries import audit_entry


class SettingsService:
    """Runtime-editable settings: `app_settings` rows over the defaults from the environment config."""

    def __init__(self, uow_factory: UnitOfWorkFactory, clock: Clock, defaults: RuntimeSettings) -> None:
        self._uow = uow_factory
        self._clock = clock
        self._defaults = defaults

    async def current(self) -> RuntimeSettings:
        async with self._uow() as uow:
            return merge(self._defaults, await uow.settings.all())

    async def get(self) -> RuntimeSettingsDto:
        return RuntimeSettingsDto.model_validate(await self.current())

    async def update(self, actor: Actor, dto: RuntimeSettingsUpdateDto) -> Result[RuntimeSettingsDto]:
        if not actor.can(Permission.SETTINGS_MANAGE):
            return Err("auth.forbidden")
        changes = dto.model_dump(exclude_none=True)
        async with self._uow() as uow:
            before = merge(self._defaults, await uow.settings.all())
            after = validate_changes(before, changes)
            if after is None:
                return Err("settings.invalid")
            changed = {
                f: v
                for f, v in after.model_dump(mode="json").items()
                if v != before.model_dump(mode="json")[f]
            }
            for field, value in changed.items():
                await uow.settings.set(key_of(field), value)
            if changed:
                data = {"before": {f: before.model_dump(mode="json")[f] for f in changed}, "after": changed}
                await uow.audit.add(
                    audit_entry(actor, AuditAction.SETTINGS_UPDATED, AuditEntity.SETTING, None, data)
                )
            await uow.commit()
        return Ok(RuntimeSettingsDto.model_validate(after))
