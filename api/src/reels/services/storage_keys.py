"""Where things live in storage: keys hold only ids, versions and fixed names."""

import uuid


def page_asset_key(page_id: uuid.UUID, name: str) -> str:
    return f"pages/{page_id}/assets/{name}"


def reel_media_key(reel_id: uuid.UUID, version: int, name: str) -> str:
    return f"reels/{reel_id}/v{version}/{name}"


def audio_cache_key(audio_hash: str) -> str:
    return f"audio-cache/{audio_hash}.wav"
