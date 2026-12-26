import uuid

import uuid6
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from reels.db.models.scene_audio_cache import SceneAudioCache
from reels.dtos.base import CamelModel
from reels.repositories.base_repository import BaseRepository


class SceneAudioRecord(CamelModel):
    hash: str
    audio_key: str
    duration_sec: float


class SceneAudioRepository(BaseRepository):
    async def get(self, audio_hash: str) -> SceneAudioRecord | None:
        row = await self._session.scalar(
            select(SceneAudioCache).where(
                SceneAudioCache.hash == audio_hash, SceneAudioCache.deleted_at.is_(None)
            )
        )
        if row is None:
            return None
        return SceneAudioRecord(hash=row.hash, audio_key=row.audio_key, duration_sec=row.duration_sec)

    async def add(self, audio_hash: str, audio_key: str, duration_sec: float) -> None:
        """Idempotent: two workers synthesising the same scene leave one row."""
        now = self._clock.now()
        new: uuid.UUID = uuid6.uuid7()
        await self._session.execute(
            insert(SceneAudioCache)
            .values(
                id=new,
                hash=audio_hash,
                audio_key=audio_key,
                duration_sec=duration_sec,
                created_at=now,
                updated_at=now,
            )
            .on_conflict_do_nothing(index_elements=[SceneAudioCache.hash])
        )
