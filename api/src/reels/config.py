"""The only reader of the environment: every key the code reads, with its default (secrets: empty)."""

import os
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

from reels.constants.generation import CHILD_ENV_PASSTHROUGH
from reels.enums.app_env import AppEnv
from reels.enums.integration_mode import IntegrationMode
from reels.enums.late_approval_policy import LateApprovalPolicy
from reels.enums.storage_backend import StorageBackend

SERVER_FORBIDDEN_ENVS = frozenset({AppEnv.STAGING, AppEnv.PRODUCTION})


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # core
    app_env: AppEnv = AppEnv.LOCAL
    public_base_url: str = "http://localhost:3000"
    log_level: str = "INFO"
    database_url: str = "postgresql+asyncpg://reels:reels@localhost:5432/ml_reels_agent_dev"
    test_database_url: str = "postgresql+asyncpg://reels:reels@localhost:5432/ml_reels_agent_test"
    app_secret_key: str = ""
    app_encryption_key: str = ""
    session_ttl_hours: int = 168
    max_failed_logins: int = 5
    lockout_minutes: int = 15
    login_rate_limit_attempts: int = 10
    login_rate_limit_window_sec: int = 60
    reset_token_ttl_minutes: int = 60
    argon2_time_cost: int = 3
    argon2_memory_kib: int = 65536
    argon2_parallelism: int = 4

    # integration modes
    agent_mode: IntegrationMode = IntegrationMode.FAKE
    tts_mode: IntegrationMode = IntegrationMode.FAKE
    renderer_mode: IntegrationMode = IntegrationMode.FAKE
    telegram_mode: IntegrationMode = IntegrationMode.FAKE
    instagram_mode: IntegrationMode = IntegrationMode.FAKE
    storage_mode: IntegrationMode = IntegrationMode.FAKE

    # storage
    storage_backend: StorageBackend = StorageBackend.LOCAL
    storage_dir: str = "storage"
    s3_bucket: str = ""
    s3_region: str = ""
    s3_endpoint_url: str = ""
    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""

    # agent (Claude Code CLI)
    anthropic_api_key: str = ""
    claude_code_oauth_token: str = ""
    agent_timeout_sec: int = 900
    agent_max_turns: int = 40

    # tts / renderer / studio
    tts_server_url: str = "http://localhost:8100"
    tts_model_version: str = "mozhi-v1"
    tts_timeout_sec: int = 300
    render_timeout_sec: int = 900
    fake_render_size_divisor: int = 1
    work_dir: str = "work"
    studio_dir: str = "../studio"

    # telegram
    telegram_bot_token: str = ""
    telegram_allowed_chat_ids: str = ""
    telegram_max_video_mb: int = 48
    telegram_link_code_ttl_minutes: int = 10

    # instagram
    ig_graph_base_url: str = "https://graph.facebook.com"
    ig_token_base_url: str = "https://graph.instagram.com"
    ig_graph_version: str = "v21.0"
    ig_timeout_sec: int = 60
    ig_poll_sec: int = 10
    ig_token_refresh_days: int = 10
    ig_poll_max_attempts: int = 90
    ig_media_url_ttl_sec: int = 10800

    # scheduler and jobs
    scheduler_tick_sec: int = 30
    job_backoff_base_sec: int = 30
    generate_concurrency: int = 1
    job_poll_sec: int = 2
    job_timeout_sec: int = 600
    generate_job_timeout_sec: int = 3600
    publish_job_timeout_sec: int = 1800
    job_max_attempts: int = 3
    work_dir_retention_days: int = 7
    media_retention_days: int = 90

    # runtime-editable defaults (overridden by app_settings rows)
    generate_lead_hours: int = 24
    remind_before_hours: int = 3
    late_approval_policy: LateApprovalPolicy = LateApprovalPolicy.NEXT_FREE_SLOT
    min_planned_ahead: int = 3
    plan_weekday: int = 6
    plan_horizon_days: int = 14
    metrics_interval_hours: int = 6
    metrics_window_days: int = 30
    tts_voices: str = "Thara"
    tts_emotions: str = "neutral,happy,sad,angry"
    tts_styles: str = "news"
    scene_padding_sec: float = 0.3

    # lookups and horizons
    brand_fonts: str = "Manjari,Noto Sans Malayalam"
    slot_search_days: int = 28
    media_url_ttl_sec: int = 3600
    approval_token_ttl_hours: int = 72

    # tts-server
    hf_token: str = ""
    mozhi_backend: str = "onnx"
    mozhi_model_dir: str = "models/mozhi"

    @staticmethod
    def render_process_env() -> dict[str, str]:
        """Environment for the HyperFrames render: a short allow-list, no secrets."""
        return {k: v for k in CHILD_ENV_PASSTHROUGH if (v := os.environ.get(k)) is not None}

    def agent_process_env(self) -> dict[str, str]:
        """Environment for `claude`: the allow-list plus its own credential and nothing else. The agent reads
        user-written comments and runs with permissions skipped, so no other secret may be visible to it."""
        env = self.render_process_env()
        if self.claude_code_oauth_token:
            env["CLAUDE_CODE_OAUTH_TOKEN"] = self.claude_code_oauth_token
        elif self.anthropic_api_key:
            env["ANTHROPIC_API_KEY"] = self.anthropic_api_key
        return env

    def allowed_chat_ids(self) -> frozenset[int]:
        """`TELEGRAM_ALLOWED_CHAT_IDS` as numbers (comma separated); raises ValueError on a non-number."""
        return frozenset(int(part) for part in self.telegram_allowed_chat_ids.split(",") if part.strip())

    @property
    def is_server(self) -> bool:
        return self.app_env not in {AppEnv.LOCAL, AppEnv.DEVELOPMENT, AppEnv.TESTING}


@lru_cache
def get_settings() -> Settings:
    return Settings()
