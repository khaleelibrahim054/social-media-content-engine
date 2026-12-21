"""Runtime-editable settings (spec §9): the typed shape, validation and merge of stored overrides."""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from reels.enums.late_approval_policy import LateApprovalPolicy


class RuntimeSettings(BaseModel):
    """Effective values. Field names are lower-case versions of the `app_settings.key` values."""

    model_config = ConfigDict(extra="forbid", validate_assignment=True)

    generate_lead_hours: int = Field(ge=1, le=240)
    remind_before_hours: int = Field(ge=1, le=240)
    late_approval_policy: LateApprovalPolicy
    min_planned_ahead: int = Field(ge=0, le=60)
    plan_weekday: int = Field(ge=0, le=6)
    plan_horizon_days: int = Field(ge=1, le=90)
    metrics_interval_hours: int = Field(ge=1, le=168)
    metrics_window_days: int = Field(ge=1, le=365)
    tts_voices: list[str] = Field(min_length=1)
    tts_emotions: list[str] = Field(min_length=1)
    scene_padding_sec: float = Field(ge=0, le=5)


def key_of(field: str) -> str:
    """Storage key of a field: `generate_lead_hours` -> `GENERATE_LEAD_HOURS`."""
    return field.upper()


def field_of(key: str) -> str:
    return key.lower()


def known_keys() -> set[str]:
    return {key_of(f) for f in RuntimeSettings.model_fields}


def merge(defaults: RuntimeSettings, overrides: dict[str, Any]) -> RuntimeSettings:
    """Defaults with stored overrides applied (unknown or invalid stored keys are ignored)."""
    values = defaults.model_dump()
    for key, value in overrides.items():
        if key in known_keys():
            candidate = {**values, field_of(key): value}
            try:
                RuntimeSettings.model_validate(candidate)
            except ValidationError:
                continue
            values = candidate
    return RuntimeSettings.model_validate(values)


def validate_changes(current: RuntimeSettings, changes: dict[str, Any]) -> RuntimeSettings | None:
    """The settings after applying `changes` (keyed by field name), or None when a value is invalid."""
    try:
        return RuntimeSettings.model_validate({**current.model_dump(), **changes})
    except ValidationError:
        return None
