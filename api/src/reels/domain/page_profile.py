"""The page profile (spec §4): validated shape of `pages.profile`."""

import re
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic.alias_generators import to_camel

from reels.constants.limits import (
    HASHTAG_MAX_COUNT,
    REEL_LENGTH_MAX_SEC,
    REEL_LENGTH_MIN_SEC,
    TEXT_LONG_MAX_LENGTH,
)

HEX_COLOUR = re.compile(r"^#[0-9a-fA-F]{6}$")


class ProfileModel(BaseModel):
    """Stored in snake_case (the runtime agent reads it); the API speaks camelCase and accepts both."""

    model_config = ConfigDict(extra="forbid", alias_generator=to_camel, populate_by_name=True)


class Brand(ProfileModel):
    primary: str
    secondary: str
    font: str

    @field_validator("primary", "secondary")
    @classmethod
    def _colour(cls, value: str) -> str:
        if not HEX_COLOUR.match(value):
            raise ValueError("pages.profile.invalid_colour")
        return value


class Voice(ProfileModel):
    name: str
    default_emotion: str
    style: str | None = None


class LengthRange(ProfileModel):
    min: int = Field(ge=REEL_LENGTH_MIN_SEC, le=REEL_LENGTH_MAX_SEC)
    max: int = Field(ge=REEL_LENGTH_MIN_SEC, le=REEL_LENGTH_MAX_SEC)


class PageProfile(ProfileModel):
    about: str = Field(max_length=TEXT_LONG_MAX_LENGTH)
    audience: str = Field(max_length=TEXT_LONG_MAX_LENGTH)
    tone: str = Field(max_length=TEXT_LONG_MAX_LENGTH)
    allow_manglish_words: bool = True
    brand: Brand
    voice: Voice
    cta: str = Field(default="", max_length=TEXT_LONG_MAX_LENGTH)
    content_pillars: list[str] = Field(default_factory=list)
    do_not: list[str] = Field(default_factory=list)
    hashtags_base: list[str] = Field(default_factory=list, max_length=HASHTAG_MAX_COUNT)
    reel_length_sec: LengthRange
    assets: list[str] = Field(default_factory=list)


def valid_timezone(name: str) -> bool:
    try:
        ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError, OSError):
        return False
    return True


def profile_picker_errors(
    profile: PageProfile, voices: list[str], emotions: list[str], fonts: list[str]
) -> list[str]:
    """Error keys for values that must be picked from a list (voice, emotion, font)."""
    errors: list[str] = []
    if profile.voice.name not in voices:
        errors.append("pages.profile.unknown_voice")
    if profile.voice.default_emotion not in emotions:
        errors.append("pages.profile.unknown_emotion")
    if profile.brand.font not in fonts:
        errors.append("pages.profile.unknown_font")
    if profile.reel_length_sec.min > profile.reel_length_sec.max:
        errors.append("pages.profile.invalid_length_range")
    return errors
