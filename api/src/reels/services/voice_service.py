from dataclasses import dataclass
from pathlib import Path

from reels.domain.scene_audio import scene_audio_hash, scene_duration
from reels.domain.script_schema import Script
from reels.integrations.errors import StorageNotFoundError
from reels.integrations.media.client import MediaTools
from reels.integrations.storage.client import StorageClient
from reels.integrations.tts.client import TtsClient
from reels.repositories.unit_of_work import UnitOfWorkFactory
from reels.services.generation_workdir import write_json
from reels.services.storage_keys import audio_cache_key


@dataclass(frozen=True)
class VoiceResult:
    durations: dict[str, float]  # scene number -> seconds, plus "total"
    synthesised: int  # scenes that were not in the cache


class VoiceService:
    """Spec §7 step 2: a voice per scene (cached), then `audio/voice.wav` and `durations.json`."""

    def __init__(
        self,
        uow_factory: UnitOfWorkFactory,
        tts: TtsClient,
        storage: StorageClient,
        media: MediaTools,
        model_version: str,
    ) -> None:
        self._uow = uow_factory
        self._tts = tts
        self._storage = storage
        self._media = media
        self._model = model_version

    async def voice(self, script: Script, voice: str, workdir: Path, padding_sec: float) -> VoiceResult:
        audio_dir = workdir / "audio"
        audio_dir.mkdir(exist_ok=True)
        parts: list[tuple[Path, float]] = []
        durations: dict[str, float] = {}
        synthesised = 0
        for scene in script.scenes:
            audio_hash = scene_audio_hash(voice, scene.emotion, scene.style, scene.voiceover, self._model)
            path = audio_dir / f"scene-{scene.n}.wav"
            cached = await self._from_cache(audio_hash, path)
            if cached is None:
                cached = await self._synthesise(
                    audio_hash, voice, scene.emotion, scene.style, scene.voiceover, path
                )
                synthesised += 1
            length = scene_duration(cached, padding_sec)
            durations[str(scene.n)] = length
            parts.append((path, length))
        await self._media.concat_audio(parts, audio_dir / "voice.wav")
        durations["total"] = round(sum(length for _, length in parts), 3)
        write_json(workdir / "durations.json", durations)
        return VoiceResult(durations, synthesised)

    async def _from_cache(self, audio_hash: str, path: Path) -> float | None:
        async with self._uow() as uow:
            row = await uow.scene_audio.get(audio_hash)
        if row is None:
            return None
        try:
            path.write_bytes(await self._storage.get(row.audio_key))
        except StorageNotFoundError:  # the file was cleaned up: synthesise again
            return None
        return row.duration_sec

    async def _synthesise(
        self, audio_hash: str, voice: str, emotion: str, style: str | None, text: str, path: Path
    ) -> float:
        data = await self._tts.synthesize(text, voice, emotion, style)
        path.write_bytes(data)
        length = await self._media.duration(path)
        key = audio_cache_key(audio_hash)
        await self._storage.put(key, data, "audio/wav")
        async with self._uow() as uow:
            await uow.scene_audio.add(audio_hash, key, length)
            await uow.commit()
        return length
