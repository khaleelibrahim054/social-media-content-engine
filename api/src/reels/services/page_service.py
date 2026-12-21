import uuid
from collections.abc import Awaitable, Callable

from reels.auth.actor import Actor
from reels.clock_protocol import Clock
from reels.constants.audit_actions import AuditAction, AuditEntity
from reels.constants.limits import ASSET_CONTENT_TYPES, ASSET_MAX_BYTES, ASSET_NAME_PATTERN
from reels.constants.permissions import Permission
from reels.domain.domain_re import matches
from reels.domain.page_profile import profile_picker_errors, valid_timezone
from reels.domain.reel_workflow import ACTIVE_STATUSES
from reels.domain.token_cipher import TokenCipher
from reels.dtos.page import AssetDto, PageDto, PageWriteDto, SlotDto, SlotWriteDto, TestResultDto
from reels.integrations.errors import IntegrationError
from reels.integrations.instagram.client import InstagramClient
from reels.integrations.storage.client import StorageClient
from reels.integrations.telegram.client import TelegramClient
from reels.repositories.unit_of_work import UnitOfWork, UnitOfWorkFactory
from reels.result import Err, Ok, Result
from reels.services.audit_entries import audit_entry
from reels.services.page_mapping import page_dto, slot_dto
from reels.services.settings_service import SettingsService


class PageService:
    """Pages (brand profile + Instagram/Telegram connection), their assets and posting slots."""

    def __init__(
        self,
        uow_factory: UnitOfWorkFactory,
        clock: Clock,
        settings: SettingsService,
        storage: StorageClient,
        instagram: InstagramClient,
        telegram: TelegramClient,
        cipher: TokenCipher,
        fonts: list[str],
        asset_url_ttl_sec: int,
    ) -> None:
        self._uow = uow_factory
        self._clock = clock
        self._settings = settings
        self._storage = storage
        self._instagram = instagram
        self._telegram = telegram
        self._cipher = cipher
        self._fonts = fonts
        self._asset_ttl = asset_url_ttl_sec

    # reads
    async def list_pages(self) -> list[PageDto]:
        async with self._uow() as uow:
            return [page_dto(p) for p in await uow.pages.all_pages()]

    async def get(self, page_id: uuid.UUID) -> PageDto | None:
        async with self._uow() as uow:
            page = await uow.pages.get(page_id)
        return page_dto(page) if page else None

    # writes
    async def create(self, actor: Actor, dto: PageWriteDto) -> Result[PageDto]:
        if not actor.can(Permission.PAGES_MANAGE):
            return Err("auth.forbidden")
        invalid = await self._invalid(dto)
        if invalid:
            return Err(invalid)
        async with self._uow() as uow:
            if await uow.pages.slug_taken(dto.slug):
                return Err("pages.slug_exists")
            page_id = await uow.pages.add(
                dto.name.strip(), dto.slug, dto.timezone, dto.profile.model_dump(mode="json")
            )
            err = await self._apply_connection(uow, page_id, dto)
            if err:
                return Err(err)
            await uow.audit.add(
                audit_entry(actor, AuditAction.PAGE_CREATED, AuditEntity.PAGE, page_id, {"slug": dto.slug})
            )
            await uow.commit()
            page = await uow.pages.get(page_id)
        assert page is not None
        return Ok(page_dto(page))

    async def update(self, actor: Actor, page_id: uuid.UUID, dto: PageWriteDto) -> Result[PageDto]:
        if not actor.can(Permission.PAGES_MANAGE):
            return Err("auth.forbidden")
        invalid = await self._invalid(dto)
        if invalid:
            return Err(invalid)
        async with self._uow() as uow:
            page = await uow.pages.get(page_id)
            if page is None:
                return Err("pages.not_found")
            if await uow.pages.slug_taken(dto.slug, excluding=page_id):
                return Err("pages.slug_exists")
            profile = dto.profile.model_dump(mode="json")
            profile["assets"] = page.profile.get("assets", [])  # assets change only through the asset routes
            await uow.pages.update(
                page_id,
                name=dto.name.strip(),
                slug=dto.slug,
                timezone=dto.timezone,
                profile=profile,
                active=dto.active,
            )
            err = await self._apply_connection(uow, page_id, dto)
            if err:
                return Err(err)
            changed = sorted(
                k for k in ("name", "slug", "timezone", "active") if getattr(page, k) != getattr(dto, k)
            )
            data = {"changed": changed, "token_replaced": bool(dto.ig_access_token)}
            await uow.audit.add(audit_entry(actor, AuditAction.PAGE_UPDATED, AuditEntity.PAGE, page_id, data))
            await uow.commit()
            updated = await uow.pages.get(page_id)
        assert updated is not None
        return Ok(page_dto(updated))

    async def delete(self, actor: Actor, page_id: uuid.UUID) -> Result[None]:
        if not actor.can(Permission.PAGES_MANAGE):
            return Err("auth.forbidden")
        async with self._uow() as uow:
            if await uow.pages.get(page_id) is None:
                return Err("pages.not_found")
            if await uow.reels.with_status_for_page(page_id, ACTIVE_STATUSES):
                return Err("pages.in_use")
            await uow.pages.soft_delete(page_id)
            await uow.audit.add(audit_entry(actor, AuditAction.PAGE_DELETED, AuditEntity.PAGE, page_id))
            await uow.commit()
        return Ok(None)

    async def _invalid(self, dto: PageWriteDto) -> str | None:
        if not valid_timezone(dto.timezone):
            return "pages.invalid_timezone"
        runtime = await self._settings.current()
        problems = profile_picker_errors(dto.profile, runtime.tts_voices, runtime.tts_emotions, self._fonts)
        return problems[0] if problems else None

    async def _apply_connection(self, uow: UnitOfWork, page_id: uuid.UUID, dto: PageWriteDto) -> str | None:
        values: dict[str, object] = {"ig_user_id": dto.ig_user_id, "telegram_chat_id": dto.telegram_chat_id}
        if dto.ig_access_token:
            if not self._cipher.available:
                return "pages.encryption_unavailable"
            values["ig_access_token"] = self._cipher.encrypt(dto.ig_access_token)
            values["ig_token_expires_at"] = dto.ig_token_expires_at
        await uow.pages.update(page_id, **values)
        return None

    # assets
    async def list_assets(self, page_id: uuid.UUID) -> Result[list[AssetDto]]:
        async with self._uow() as uow:
            page = await uow.pages.get(page_id)
        if page is None:
            return Err("pages.not_found")
        names: list[str] = list(page.profile.get("assets", []))
        assets = [
            AssetDto(name=n, url=await self._storage.signed_url(_asset_key(page_id, n), self._asset_ttl))
            for n in names
        ]
        return Ok(assets)

    async def add_asset(
        self, actor: Actor, page_id: uuid.UUID, name: str, content_type: str, data: bytes
    ) -> Result[AssetDto]:
        if not actor.can(Permission.PAGES_MANAGE):
            return Err("auth.forbidden")
        if not matches(ASSET_NAME_PATTERN, name):
            return Err("pages.asset_invalid_name")
        if content_type not in ASSET_CONTENT_TYPES:
            return Err("pages.asset_invalid_type")
        if not data or len(data) > ASSET_MAX_BYTES:
            return Err("pages.asset_invalid_size")
        async with self._uow() as uow:
            page = await uow.pages.get(page_id)
            if page is None:
                return Err("pages.not_found")
            key = _asset_key(page_id, name)
            await self._storage.put(key, data, content_type)
            assets = [a for a in page.profile.get("assets", []) if a != name] + [name]
            await uow.pages.update(page_id, profile={**page.profile, "assets": assets})
            data_out = {"name": name, "size": len(data), "content_type": content_type}
            await uow.audit.add(
                audit_entry(actor, AuditAction.PAGE_ASSET_ADDED, AuditEntity.PAGE, page_id, data_out)
            )
            await uow.commit()
        return Ok(AssetDto(name=name, url=await self._storage.signed_url(key, self._asset_ttl)))

    async def delete_asset(self, actor: Actor, page_id: uuid.UUID, name: str) -> Result[None]:
        if not actor.can(Permission.PAGES_MANAGE):
            return Err("auth.forbidden")
        async with self._uow() as uow:
            page = await uow.pages.get(page_id)
            if page is None:
                return Err("pages.not_found")
            assets: list[str] = list(page.profile.get("assets", []))
            if name not in assets:
                return Err("pages.asset_not_found")
            await self._storage.delete(_asset_key(page_id, name))
            await uow.pages.update(
                page_id, profile={**page.profile, "assets": [a for a in assets if a != name]}
            )
            await uow.audit.add(
                audit_entry(actor, AuditAction.PAGE_ASSET_DELETED, AuditEntity.PAGE, page_id, {"name": name})
            )
            await uow.commit()
        return Ok(None)

    # slots
    async def list_slots(self, page_id: uuid.UUID) -> Result[list[SlotDto]]:
        async with self._uow() as uow:
            if await uow.pages.get(page_id) is None:
                return Err("pages.not_found")
            return Ok([slot_dto(s) for s in await uow.pages.slots(page_id)])

    async def add_slot(self, actor: Actor, page_id: uuid.UUID, dto: SlotWriteDto) -> Result[SlotDto]:
        if not actor.can(Permission.PAGES_MANAGE):
            return Err("auth.forbidden")
        async with self._uow() as uow:
            if await uow.pages.get(page_id) is None:
                return Err("pages.not_found")
            if await uow.pages.slot_exists(page_id, dto.weekday, dto.local_time):
                return Err("slots.exists")
            slot_id = await uow.pages.add_slot(page_id, dto.weekday, dto.local_time, dto.active)
            data = {"weekday": dto.weekday, "local_time": dto.local_time.isoformat(), "active": dto.active}
            await uow.audit.add(audit_entry(actor, AuditAction.SLOT_CREATED, AuditEntity.SLOT, slot_id, data))
            await uow.commit()
            slot = await uow.pages.get_slot(page_id, slot_id)
        assert slot is not None
        return Ok(slot_dto(slot))

    async def update_slot(
        self, actor: Actor, page_id: uuid.UUID, slot_id: uuid.UUID, dto: SlotWriteDto
    ) -> Result[SlotDto]:
        if not actor.can(Permission.PAGES_MANAGE):
            return Err("auth.forbidden")
        async with self._uow() as uow:
            if await uow.pages.get_slot(page_id, slot_id) is None:
                return Err("slots.not_found")
            if await uow.pages.slot_exists(page_id, dto.weekday, dto.local_time, excluding=slot_id):
                return Err("slots.exists")
            await uow.pages.update_slot(slot_id, dto.weekday, dto.local_time, dto.active)
            data = {"weekday": dto.weekday, "local_time": dto.local_time.isoformat(), "active": dto.active}
            await uow.audit.add(audit_entry(actor, AuditAction.SLOT_UPDATED, AuditEntity.SLOT, slot_id, data))
            await uow.commit()
            slot = await uow.pages.get_slot(page_id, slot_id)
        assert slot is not None
        return Ok(slot_dto(slot))

    async def delete_slot(self, actor: Actor, page_id: uuid.UUID, slot_id: uuid.UUID) -> Result[None]:
        if not actor.can(Permission.PAGES_MANAGE):
            return Err("auth.forbidden")
        async with self._uow() as uow:
            if await uow.pages.get_slot(page_id, slot_id) is None:
                return Err("slots.not_found")
            await uow.pages.soft_delete_slot(slot_id)
            await uow.audit.add(audit_entry(actor, AuditAction.SLOT_DELETED, AuditEntity.SLOT, slot_id))
            await uow.commit()
        return Ok(None)

    # connection tests
    async def test_instagram(self, actor: Actor, page_id: uuid.UUID) -> Result[TestResultDto]:
        if not actor.can(Permission.PAGES_MANAGE):
            return Err("auth.forbidden")
        async with self._uow() as uow:
            page = await uow.pages.get(page_id)
        if page is None:
            return Err("pages.not_found")
        token = self._cipher.decrypt(page.ig_access_token_cipher) if page.ig_access_token_cipher else None
        if not page.ig_user_id or token is None:
            result = TestResultDto(ok=False, detail="pages.instagram_not_connected")
        else:
            result = await self._attempt(
                lambda: self._instagram.account_username(page.ig_user_id or "", token)
            )
        await self._audit_test(actor, page_id, "instagram", result.ok)
        return Ok(result)

    async def test_telegram(self, actor: Actor, page_id: uuid.UUID) -> Result[TestResultDto]:
        if not actor.can(Permission.PAGES_MANAGE):
            return Err("auth.forbidden")
        async with self._uow() as uow:
            page = await uow.pages.get(page_id)
        if page is None:
            return Err("pages.not_found")
        chat_id = page.telegram_chat_id
        if chat_id is None:
            result = TestResultDto(ok=False, detail="pages.telegram_not_connected")
        else:
            result = await self._attempt(lambda: self._telegram_ping(chat_id, page.name))
        await self._audit_test(actor, page_id, "telegram", result.ok)
        return Ok(result)

    async def _telegram_ping(self, chat_id: int, page_name: str) -> str:
        await self._telegram.send_message(chat_id, f"Connection test for {page_name}: OK")
        return "sent"

    @staticmethod
    async def _attempt(call: Callable[[], Awaitable[str]]) -> TestResultDto:
        try:
            return TestResultDto(ok=True, detail=await call())
        except IntegrationError as error:
            return TestResultDto(ok=False, detail=str(error))

    async def _audit_test(self, actor: Actor, page_id: uuid.UUID, target: str, ok: bool) -> None:
        async with self._uow() as uow:
            data = {"target": target, "ok": ok}
            await uow.audit.add(
                audit_entry(actor, AuditAction.PAGE_INTEGRATION_TESTED, AuditEntity.PAGE, page_id, data)
            )
            await uow.commit()


def _asset_key(page_id: uuid.UUID, name: str) -> str:
    return f"pages/{page_id}/assets/{name}"
