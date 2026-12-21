import shutil
from datetime import timedelta
from pathlib import Path

from reels.auth.actor import Actor
from reels.clock_protocol import Clock
from reels.constants.audit_actions import AuditAction, AuditEntity
from reels.integrations.storage.client import StorageClient
from reels.repositories.unit_of_work import UnitOfWorkFactory
from reels.services.audit_entries import audit_entry


class StorageCleanupService:
    """`CleanupStorage` (spec §13): work dirs older than WORK_DIR_RETENTION_DAYS, and media of non-published
    versions of reels published more than MEDIA_RETENTION_DAYS ago. The published version is never touched."""

    def __init__(
        self,
        uow_factory: UnitOfWorkFactory,
        clock: Clock,
        storage: StorageClient,
        work_dir: Path,
        work_dir_retention_days: int,
        media_retention_days: int,
    ) -> None:
        self._uow = uow_factory
        self._clock = clock
        self._storage = storage
        self._work_dir = work_dir
        self._work_days = work_dir_retention_days
        self._media_days = media_retention_days

    async def run(self) -> tuple[int, int]:
        """Returns (work dirs removed, media versions cleared)."""
        dirs = self._remove_old_work_dirs()
        versions = await self._clear_old_media()
        if dirs or versions:
            async with self._uow() as uow:
                data = {"work_dirs": dirs, "media_versions": versions}
                await uow.audit.add(
                    audit_entry(Actor.system(), AuditAction.STORAGE_CLEANED, AuditEntity.STORAGE, None, data)
                )
                await uow.commit()
        return dirs, versions

    def _remove_old_work_dirs(self) -> int:
        if not self._work_dir.is_dir():
            return 0
        limit = (self._clock.now() - timedelta(days=self._work_days)).timestamp()
        removed = 0
        for entry in self._work_dir.iterdir():
            if entry.is_dir() and entry.stat().st_mtime < limit:
                shutil.rmtree(entry, ignore_errors=True)
                removed += 1
        return removed

    async def _clear_old_media(self) -> int:
        cleared = 0
        async with self._uow() as uow:
            for reel in await uow.reels.published_before(
                self._clock.now() - timedelta(days=self._media_days)
            ):
                for version in await uow.reels.versions(reel.id):
                    keys = [k for k in (version.video_key, version.preview_key, version.thumbnail_key) if k]
                    if version.version == reel.approved_version or not keys:
                        continue
                    for key in keys:
                        await self._storage.delete(key)
                    await uow.reels.clear_version_media(reel.id, version.version)
                    cleared += 1
            await uow.commit()
        return cleared
