from typing import Any

from sqlalchemy import select

from reels.db.models.app_setting import AppSetting
from reels.repositories.base_repository import BaseRepository


class SettingsRepository(BaseRepository):
    async def all(self) -> dict[str, Any]:
        rows = await self._session.scalars(select(AppSetting).where(AppSetting.deleted_at.is_(None)))
        return {row.key: row.value for row in rows}

    async def set(self, key: str, value: Any) -> None:
        now = self._clock.now()
        row = await self._session.scalar(select(AppSetting).where(AppSetting.key == key))
        if row is None:
            self._session.add(AppSetting(key=key, value=value, created_at=now, updated_at=now))
        else:
            row.value = value
            row.deleted_at = None
            row.updated_at = now
        await self._session.flush()
