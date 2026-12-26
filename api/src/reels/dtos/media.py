from dataclasses import dataclass


@dataclass(frozen=True)
class MediaFile:
    data: bytes
    content_type: str
