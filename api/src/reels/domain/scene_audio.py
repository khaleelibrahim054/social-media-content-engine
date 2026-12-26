"""Scene audio cache key and scene durations (spec §7 step 2)."""

import hashlib


def scene_audio_hash(voice: str, emotion: str, style: str | None, text: str, model_version: str) -> str:
    """SHA-256 of everything that changes how a scene sounds. An unchanged scene reuses its audio."""
    parts = [voice, emotion, style or "", text, model_version]
    return hashlib.sha256("\x1f".join(parts).encode("utf-8")).hexdigest()


def scene_duration(audio_sec: float, padding_sec: float) -> float:
    """Audio length plus padding, rounded to milliseconds so the sum of scenes is exact in the composition."""
    return round(audio_sec + padding_sec, 3)
