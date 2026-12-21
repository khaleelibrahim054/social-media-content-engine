from reels.dtos.base import CamelModel
from reels.enums.late_approval_policy import LateApprovalPolicy


class RuntimeSettingsDto(CamelModel):
    generate_lead_hours: int
    remind_before_hours: int
    late_approval_policy: LateApprovalPolicy
    min_planned_ahead: int
    plan_weekday: int
    plan_horizon_days: int
    metrics_interval_hours: int
    metrics_window_days: int
    tts_voices: list[str]
    tts_emotions: list[str]
    scene_padding_sec: float


class RuntimeSettingsUpdateDto(CamelModel):
    generate_lead_hours: int | None = None
    remind_before_hours: int | None = None
    late_approval_policy: LateApprovalPolicy | None = None
    min_planned_ahead: int | None = None
    plan_weekday: int | None = None
    plan_horizon_days: int | None = None
    metrics_interval_hours: int | None = None
    metrics_window_days: int | None = None
    tts_voices: list[str] | None = None
    tts_emotions: list[str] | None = None
    scene_padding_sec: float | None = None
