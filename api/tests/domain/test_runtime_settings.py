from reels.domain.runtime_settings import RuntimeSettings, key_of, known_keys, merge, validate_changes
from reels.enums.late_approval_policy import LateApprovalPolicy

DEFAULTS = RuntimeSettings(
    generate_lead_hours=24,
    remind_before_hours=3,
    late_approval_policy=LateApprovalPolicy.NEXT_FREE_SLOT,
    min_planned_ahead=3,
    plan_weekday=6,
    plan_horizon_days=14,
    metrics_interval_hours=6,
    metrics_window_days=30,
    tts_voices=["Thara"],
    tts_emotions=["neutral"],
    scene_padding_sec=0.3,
)


def test_every_setting_of_spec_section_9_is_editable() -> None:
    assert known_keys() == {
        "GENERATE_LEAD_HOURS",
        "REMIND_BEFORE_HOURS",
        "LATE_APPROVAL_POLICY",
        "MIN_PLANNED_AHEAD",
        "PLAN_WEEKDAY",
        "PLAN_HORIZON_DAYS", "METRICS_INTERVAL_HOURS", "METRICS_WINDOW_DAYS", "TTS_VOICES", "TTS_EMOTIONS",
        "SCENE_PADDING_SEC",
    }  # fmt: skip
    assert key_of("generate_lead_hours") == "GENERATE_LEAD_HOURS"


def test_stored_overrides_win_over_defaults_and_bad_or_unknown_ones_are_ignored() -> None:
    merged = merge(DEFAULTS, {"GENERATE_LEAD_HOURS": 48, "PLAN_WEEKDAY": 99, "NOPE": 1})
    assert merged.generate_lead_hours == 48 and merged.plan_weekday == 6


def test_changes_are_validated_as_a_whole() -> None:
    assert validate_changes(DEFAULTS, {"min_planned_ahead": 5}) is not None
    assert validate_changes(DEFAULTS, {"remind_before_hours": 0}) is None
    assert validate_changes(DEFAULTS, {"tts_voices": []}) is None
