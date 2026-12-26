import uuid
from datetime import timedelta

from reels.auth.actor import Actor
from reels.clock_protocol import Clock
from reels.constants.audit_actions import AuditAction, AuditEntity
from reels.domain.token_cipher import TokenCipher
from reels.integrations.errors import InstagramTokenError
from reels.integrations.instagram.client import InstagramClient
from reels.repositories.unit_of_work import UnitOfWorkFactory
from reels.result import Err, Ok, Result
from reels.services.audit_entries import audit_entry


class InstagramMaintenanceService:
    """Background upkeep of the Instagram connection: metric snapshots and token refresh."""

    def __init__(
        self, uow_factory: UnitOfWorkFactory, clock: Clock, instagram: InstagramClient, cipher: TokenCipher
    ) -> None:
        self._uow = uow_factory
        self._clock = clock
        self._instagram = instagram
        self._cipher = cipher

    async def collect_metrics(self, reel_id: uuid.UUID) -> Result[None]:
        """Stores one snapshot of what Instagram reports for a published reel (the only stored metrics)."""
        async with self._uow() as uow:
            reel = await uow.reels.get(reel_id)
            if reel is None or reel.ig_media_id is None:
                return Err("reels.not_found")
            page = await uow.pages.get(reel.page_id)
        token = (
            self._cipher.decrypt(page.ig_access_token_cipher)
            if page and page.ig_access_token_cipher
            else None
        )
        if token is None:
            return Err("metrics.not_connected")
        try:
            insights = await self._instagram.media_insights(token, reel.ig_media_id)
        except InstagramTokenError:
            return Err("metrics.token_expired")
        async with self._uow() as uow:
            await uow.metrics.add_snapshot(
                reel_id,
                self._clock.now(),
                insights.views,
                insights.reach,
                insights.likes,
                insights.comments,
                insights.shares,
                insights.saved,
                insights.reels_skip_rate,
                insights.raw,
            )
            await uow.commit()
        return Ok(None)

    async def refresh_token(self, page_id: uuid.UUID) -> Result[None]:
        async with self._uow() as uow:
            page = await uow.pages.get(page_id)
        if page is None:
            return Err("pages.not_found")
        token = self._cipher.decrypt(page.ig_access_token_cipher) if page.ig_access_token_cipher else None
        if token is None or not self._cipher.available:
            return Err("metrics.not_connected")
        try:
            refreshed = await self._instagram.refresh_token(token)
        except InstagramTokenError:
            return Err("metrics.token_expired")
        expires = self._clock.now() + timedelta(seconds=refreshed.expires_in_sec)
        async with self._uow() as uow:
            await uow.pages.update(
                page_id,
                ig_access_token=self._cipher.encrypt(refreshed.access_token),
                ig_token_expires_at=expires,
            )
            data = {"expires_at": expires.isoformat()}
            await uow.audit.add(
                audit_entry(Actor.system(), AuditAction.IG_TOKEN_REFRESHED, AuditEntity.PAGE, page_id, data)
            )
            await uow.commit()
        return Ok(None)
