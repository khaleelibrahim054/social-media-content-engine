"""The `script.json` contract (spec §7): validation of what the script agent wrote."""

from dataclasses import dataclass
from typing import Any

from reels.constants.limits import (
    HASHTAG_MAX_COUNT,
    SCRIPT_CAPTION_MAX_LENGTH,
    SCRIPT_ON_SCREEN_TEXT_MAX_LENGTH,
    SCRIPT_SCENES_MAX,
    SCRIPT_SCENES_MIN,
    SCRIPT_TITLE_MAX_LENGTH,
    SCRIPT_VOICEOVER_MAX_LENGTH,
)


@dataclass(frozen=True)
class Scene:
    n: int
    voiceover: str
    emotion: str
    style: str | None
    on_screen_text: str
    visual: str


@dataclass(frozen=True)
class Script:
    title: str
    caption: str
    hashtags: list[str]
    scenes: list[Scene]


@dataclass(frozen=True)
class ScriptCheck:
    script: Script | None
    errors: list[str]


def _text(value: Any, field: str, max_len: int, errors: list[str], required: bool = True) -> str:
    if not isinstance(value, str):
        errors.append(f"{field} must be a string")
        return ""
    if required and not value.strip():
        errors.append(f"{field} must not be empty")
    if len(value) > max_len:
        errors.append(f"{field} is {len(value)} characters, the limit is {max_len}")
    return value


def _scene(raw: Any, index: int, emotions: list[str], styles: list[str], errors: list[str]) -> Scene | None:
    label = f"scenes[{index}]"
    if not isinstance(raw, dict):
        errors.append(f"{label} must be an object")
        return None
    voiceover = _text(raw.get("voiceover"), f"{label}.voiceover", SCRIPT_VOICEOVER_MAX_LENGTH, errors)
    on_screen = _text(
        raw.get("on_screen_text"), f"{label}.on_screen_text", SCRIPT_ON_SCREEN_TEXT_MAX_LENGTH, errors
    )
    emotion = raw.get("emotion")
    if emotion not in emotions:
        errors.append(f"{label}.emotion {emotion!r} is not one of {emotions}")
    style = raw.get("style")
    if style is not None and style not in styles:
        errors.append(f"{label}.style {style!r} must be null or one of {styles}")
    visual = raw.get("visual", "")
    return Scene(
        n=index + 1,
        voiceover=voiceover,
        emotion=str(emotion),
        style=style if isinstance(style, str) else None,
        on_screen_text=on_screen,
        visual=visual if isinstance(visual, str) else "",
    )


def _hashtags(raw: Any, errors: list[str]) -> list[str]:
    if not isinstance(raw, list) or not all(isinstance(h, str) for h in raw):
        errors.append("hashtags must be a list of strings")
        return []
    if len(raw) > HASHTAG_MAX_COUNT:
        errors.append(f"hashtags has {len(raw)} entries, the limit is {HASHTAG_MAX_COUNT}")
    if any(not h.startswith("#") or len(h) < 2 or " " in h for h in raw):
        errors.append("every hashtag must start with # and contain no spaces")
    return list(raw)


def check_script(raw: Any, emotions: list[str], styles: list[str]) -> ScriptCheck:
    """Validates a parsed `script.json`. All problems are listed (the agent gets them on its retry)."""
    if not isinstance(raw, dict):
        return ScriptCheck(None, ["script.json must be a JSON object"])
    errors: list[str] = []
    title = _text(raw.get("title"), "title", SCRIPT_TITLE_MAX_LENGTH, errors)
    caption = _text(raw.get("caption"), "caption", SCRIPT_CAPTION_MAX_LENGTH, errors)
    hashtags = _hashtags(raw.get("hashtags"), errors)
    raw_scenes = raw.get("scenes")
    scenes: list[Scene] = []
    if not isinstance(raw_scenes, list):
        errors.append("scenes must be a list")
    else:
        if not SCRIPT_SCENES_MIN <= len(raw_scenes) <= SCRIPT_SCENES_MAX:
            errors.append(
                f"scenes has {len(raw_scenes)} entries, expected {SCRIPT_SCENES_MIN}–{SCRIPT_SCENES_MAX}"
            )
        for index, item in enumerate(raw_scenes):
            scene = _scene(item, index, emotions, styles, errors)
            if scene is not None:
                scenes.append(scene)
    if errors:
        return ScriptCheck(None, errors)
    return ScriptCheck(Script(title, caption, hashtags, scenes), [])
