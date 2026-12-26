"""Builds repositories, services and integrations; the only module that picks live or fake by mode."""

import asyncio
from collections.abc import Callable, Collection
from pathlib import Path
from typing import cast

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from reels.auth.password_hasher import PasswordHasher
from reels.auth.rate_limiter import LoginRateLimiter
from reels.clock_protocol import Clock
from reels.config import Settings
from reels.constants.limits import HEALTH_DB_TIMEOUT_SEC
from reels.db.session import create_engine, create_session_factory
from reels.domain.auth_policy import AuthPolicy
from reels.domain.job_policy import JobPolicies
from reels.domain.runtime_settings import RuntimeSettings
from reels.domain.token_cipher import TokenCipher
from reels.enums.integration_mode import IntegrationMode
from reels.enums.job_type import JobType
from reels.enums.storage_backend import StorageBackend
from reels.integrations.agent.client import AgentClient
from reels.integrations.agent.fake import FakeAgent
from reels.integrations.agent.live import LiveAgent
from reels.integrations.disabled import Disabled
from reels.integrations.instagram.client import InstagramClient
from reels.integrations.instagram.fake import FakeInstagram
from reels.integrations.instagram.live import LiveInstagram
from reels.integrations.media.client import MediaTools
from reels.integrations.media.ffmpeg import FfmpegTools
from reels.integrations.renderer.client import RendererClient
from reels.integrations.renderer.fake import FakeRenderer
from reels.integrations.renderer.live import LiveRenderer
from reels.integrations.storage.client import StorageClient
from reels.integrations.storage.fake import FakeStorage
from reels.integrations.storage.live import LiveStorage
from reels.integrations.storage.s3 import S3Storage
from reels.integrations.telegram.client import TelegramClient
from reels.integrations.telegram.fake import FakeTelegram
from reels.integrations.telegram.live import LiveTelegram
from reels.integrations.tts.client import TtsClient
from reels.integrations.tts.fake import FakeTts
from reels.integrations.tts.live import LiveTts
from reels.jobs.registry import build_registry
from reels.jobs.runner import JobRunner, Sleep
from reels.jobs.scheduler import SchedulerLoop
from reels.repositories.health_repository import HealthRepository
from reels.repositories.unit_of_work import UnitOfWork
from reels.services.approval_buttons import ApprovalButtons
from reels.services.audit_service import AuditService
from reels.services.auth_service import AuthService
from reels.services.generation_service import GenerationService
from reels.services.generation_workdir import WorkdirBuilder
from reels.services.health_service import HealthService
from reels.services.instagram_maintenance_service import InstagramMaintenanceService
from reels.services.job_enqueuer import JobEnqueuer
from reels.services.job_failure_service import JobFailureService
from reels.services.job_service import JobService
from reels.services.media_service import MediaService
from reels.services.metrics_service import MetricsService
from reels.services.notification_service import NotificationService
from reels.services.page_service import PageService
from reels.services.plan_service import PlanService
from reels.services.planning_service import PlanningService
from reels.services.publish_service import PublishService
from reels.services.reel_lifecycle_service import ReelLifecycleService
from reels.services.reel_service import ReelService
from reels.services.reel_transitioner import ReelTransitioner
from reels.services.role_service import RoleService
from reels.services.scenario_service import ScenarioService
from reels.services.scheduler_service import SchedulerService
from reels.services.settings_service import SettingsService
from reels.services.slot_finder import SlotFinder
from reels.services.storage_cleanup_service import StorageCleanupService
from reels.services.telegram_bot_service import TelegramBotService
from reels.services.telegram_button_actions import TelegramButtonActions
from reels.services.telegram_commands import TelegramCommands
from reels.services.telegram_link_service import TelegramLinkService
from reels.services.telegram_messenger import TelegramMessenger
from reels.services.user_service import UserService
from reels.services.voice_service import VoiceService
from reels.startup_checks import StartupError, ensure_startup_ok


def _split(value: str) -> list[str]:
    return [part.strip() for part in value.split(",") if part.strip()]


def runtime_defaults(settings: Settings) -> RuntimeSettings:
    """The runtime-editable settings as the environment defines them (before `app_settings` overrides)."""
    return RuntimeSettings(
        generate_lead_hours=settings.generate_lead_hours,
        remind_before_hours=settings.remind_before_hours,
        late_approval_policy=settings.late_approval_policy,
        min_planned_ahead=settings.min_planned_ahead,
        plan_weekday=settings.plan_weekday,
        plan_horizon_days=settings.plan_horizon_days,
        metrics_interval_hours=settings.metrics_interval_hours,
        metrics_window_days=settings.metrics_window_days,
        tts_voices=_split(settings.tts_voices),
        tts_emotions=_split(settings.tts_emotions),
        scene_padding_sec=settings.scene_padding_sec,
    )


def _pick[T](
    name: str, mode: IntegrationMode, fake: Callable[[], T], live: Callable[[], T] | None = None
) -> T:
    """The integration for a mode: the Fake, a Disabled stand-in (Off), the Live client, or a refusal (no live
    client is built yet)."""
    if mode is IntegrationMode.FAKE:
        return fake()
    if mode is IntegrationMode.OFF:
        return cast(T, Disabled(name))
    if live is None:
        raise StartupError(f"{name.upper()}_MODE is Live but the live {name} client is not built yet")
    return live()


class Container:
    def __init__(self, settings: Settings, clock: Clock, engine: AsyncEngine | None = None) -> None:
        ensure_startup_ok(settings)
        self.settings = settings
        self.clock = clock
        self.sleep: Sleep = asyncio.sleep
        self.engine = engine or create_engine(settings.database_url)
        self.session_factory: async_sessionmaker[AsyncSession] = create_session_factory(self.engine)
        self._hasher = PasswordHasher(
            settings.argon2_time_cost, settings.argon2_memory_kib, settings.argon2_parallelism
        )
        self._policy = AuthPolicy(
            session_ttl_hours=settings.session_ttl_hours,
            max_failed_logins=settings.max_failed_logins,
            lockout_minutes=settings.lockout_minutes,
            reset_token_ttl_minutes=settings.reset_token_ttl_minutes,
            login_rate_limit_attempts=settings.login_rate_limit_attempts,
            login_rate_limit_window_sec=settings.login_rate_limit_window_sec,
        )
        self._limiter = LoginRateLimiter(
            clock, settings.login_rate_limit_attempts, settings.login_rate_limit_window_sec
        )
        self.agent: AgentClient = _pick(
            "agent",
            settings.agent_mode,
            FakeAgent,
            lambda: LiveAgent(settings.agent_process_env(), settings.agent_max_turns),
        )
        self.tts: TtsClient = _pick(
            "tts",
            settings.tts_mode,
            FakeTts,
            lambda: LiveTts(settings.tts_server_url, settings.tts_timeout_sec),
        )
        self.renderer: RendererClient = _pick(
            "renderer",
            settings.renderer_mode,
            lambda: FakeRenderer(settings.fake_render_size_divisor),
            lambda: LiveRenderer(settings.render_process_env(), settings.render_timeout_sec),
        )
        self.media: MediaTools = FfmpegTools()
        self.telegram: TelegramClient = _pick(
            "telegram",
            settings.telegram_mode,
            FakeTelegram,
            lambda: LiveTelegram(settings.telegram_bot_token),
        )
        self.instagram: InstagramClient = _pick(
            "instagram",
            settings.instagram_mode,
            FakeInstagram,
            lambda: LiveInstagram(
                settings.ig_graph_base_url,
                settings.ig_token_base_url,
                settings.ig_graph_version,
                settings.ig_timeout_sec,
            ),
        )
        self.storage: StorageClient = _pick(
            "storage", settings.storage_mode, FakeStorage, lambda: self._live_storage(settings, clock)
        )
        self._cipher = TokenCipher(settings.app_encryption_key)
        self._policies = JobPolicies(
            job_timeout_sec=settings.job_timeout_sec,
            generate_timeout_sec=settings.generate_job_timeout_sec,
            publish_timeout_sec=settings.publish_job_timeout_sec,
            max_attempts=settings.job_max_attempts,
            backoff_base_sec=settings.job_backoff_base_sec,
            generate_concurrency=settings.generate_concurrency,
        )
        self._enqueuer = JobEnqueuer(clock, self._policies)
        self._transitioner = ReelTransitioner(clock)
        self._slots = SlotFinder(settings.slot_search_days)

    @staticmethod
    def _live_storage(settings: Settings, clock: Clock) -> StorageClient:
        if settings.storage_backend is StorageBackend.S3:
            return S3Storage(
                settings.s3_bucket,
                settings.s3_region,
                settings.s3_endpoint_url,
                settings.aws_access_key_id,
                settings.aws_secret_access_key,
            )
        return LiveStorage(settings.storage_dir, settings.public_base_url, settings.app_secret_key, clock)

    def media_service(self) -> MediaService:
        return MediaService(self.clock, self.storage, self.settings.app_secret_key)

    def metrics_service(self) -> MetricsService:
        return MetricsService(self.unit_of_work, self.clock, self.settings_service())

    def unit_of_work(self) -> UnitOfWork:
        return UnitOfWork(self.session_factory, self.clock)

    def health_service(self) -> HealthService:
        return HealthService(HealthRepository(self.session_factory, HEALTH_DB_TIMEOUT_SEC))

    def auth_service(self) -> AuthService:
        return AuthService(self.unit_of_work, self.clock, self._hasher, self._policy, self._limiter)

    def user_service(self) -> UserService:
        return UserService(self.unit_of_work, self.clock, self._hasher, self._policy)

    def role_service(self) -> RoleService:
        return RoleService(self.unit_of_work, self.clock)

    def audit_service(self) -> AuditService:
        return AuditService(self.unit_of_work)

    def scenario_service(self) -> ScenarioService:
        return ScenarioService(
            self.unit_of_work, self.clock, self._hasher, self.role_service(), self.settings.is_server
        )

    def integration_modes(self) -> dict[str, IntegrationMode]:
        s = self.settings
        return {
            "agent": s.agent_mode,
            "tts": s.tts_mode,
            "renderer": s.renderer_mode,
            "telegram": s.telegram_mode,
            "instagram": s.instagram_mode,
            "storage": s.storage_mode,
        }

    def settings_service(self) -> SettingsService:
        return SettingsService(self.unit_of_work, self.clock, runtime_defaults(self.settings))

    def page_service(self) -> PageService:
        return PageService(
            self.unit_of_work,
            self.clock,
            self.settings_service(),
            self.storage,
            self.instagram,
            self.telegram,
            self._cipher,
            _split(self.settings.brand_fonts),
            self.settings.media_url_ttl_sec,
        )

    def plan_service(self) -> PlanService:
        return PlanService(self.unit_of_work, self.clock, self._enqueuer)

    def reel_service(self) -> ReelService:
        return ReelService(
            self.unit_of_work,
            self.clock,
            self.settings_service(),
            self._transitioner,
            self._enqueuer,
            self._slots,
            self.storage,
            self.settings.media_url_ttl_sec,
        )

    def reel_lifecycle_service(self) -> ReelLifecycleService:
        return ReelLifecycleService(self.unit_of_work, self.clock, self._transitioner, self._enqueuer)

    def job_service(self) -> JobService:
        return JobService(self.unit_of_work, self.clock, self._policies)

    def scheduler_service(self) -> SchedulerService:
        return SchedulerService(
            self.unit_of_work,
            self.clock,
            self.settings_service(),
            self._enqueuer,
            self._slots,
            self.settings.ig_token_refresh_days,
        )

    def approval_buttons(self) -> ApprovalButtons:
        return ApprovalButtons(self.clock, self.settings.approval_token_ttl_hours)

    def telegram_messenger(self) -> TelegramMessenger:
        return TelegramMessenger(self.unit_of_work, self.clock, self.telegram)

    def notification_service(self) -> NotificationService:
        return NotificationService(
            self.unit_of_work,
            self.clock,
            self.telegram,
            self.storage,
            self.settings.public_base_url,
            self.approval_buttons(),
            self.telegram_messenger(),
        )

    def telegram_link_service(self) -> TelegramLinkService:
        return TelegramLinkService(
            self.unit_of_work, self.clock, self.settings.telegram_link_code_ttl_minutes
        )

    def telegram_bot_service(self) -> TelegramBotService:
        reels = self.reel_service()
        messenger = self.telegram_messenger()
        base_url = self.settings.public_base_url
        return TelegramBotService(
            self.unit_of_work,
            self.telegram,
            self.settings.allowed_chat_ids(),
            self.telegram_link_service(),
            reels,
            TelegramButtonActions(
                self.unit_of_work,
                self.clock,
                self.telegram,
                reels,
                self.approval_buttons(),
                messenger,
                base_url,
            ),
            TelegramCommands(self.unit_of_work, self.telegram, reels, base_url),
            messenger,
        )

    def publish_service(self) -> PublishService:
        return PublishService(
            self.reel_lifecycle_service(),
            self.instagram,
            self.storage,
            self._cipher,
            self.sleep,
            self.settings.ig_poll_sec,
            self.settings.ig_poll_max_attempts,
            self.settings.ig_media_url_ttl_sec,
        )

    def voice_service(self) -> VoiceService:
        return VoiceService(
            self.unit_of_work, self.tts, self.storage, self.media, self.settings.tts_model_version
        )

    def generation_service(self) -> GenerationService:
        styles = _split(self.settings.tts_styles)
        workdirs = WorkdirBuilder(
            Path(self.settings.studio_dir), Path(self.settings.work_dir), self.storage, styles
        )
        return GenerationService(
            self.reel_lifecycle_service(),
            self.settings_service(),
            workdirs,
            self.voice_service(),
            self.agent,
            self.renderer,
            self.media,
            self.storage,
            self.clock,
            self.settings.agent_timeout_sec,
            self.settings.telegram_max_video_mb,
            styles,
        )

    def planning_service(self) -> PlanningService:
        return PlanningService(
            self.unit_of_work,
            self.clock,
            self.settings_service(),
            self.agent,
            Path(self.settings.work_dir),
            self.settings.agent_timeout_sec,
        )

    def instagram_maintenance_service(self) -> InstagramMaintenanceService:
        return InstagramMaintenanceService(self.unit_of_work, self.clock, self.instagram, self._cipher)

    def storage_cleanup_service(self) -> StorageCleanupService:
        return StorageCleanupService(
            self.unit_of_work,
            self.clock,
            self.storage,
            Path(self.settings.work_dir),
            self.settings.work_dir_retention_days,
            self.settings.media_retention_days,
        )

    def job_failure_service(self) -> JobFailureService:
        return JobFailureService(self.reel_lifecycle_service(), self.notification_service())

    def job_runner(self, only_types: Collection[JobType] = ()) -> JobRunner:
        handlers = build_registry(
            self.planning_service(),
            self.generation_service(),
            self.notification_service(),
            self.publish_service(),
            self.instagram_maintenance_service(),
            self.storage_cleanup_service(),
        )
        return JobRunner(
            self.job_service(),
            handlers,
            self.job_failure_service(),
            self._policies,
            self.settings.job_poll_sec,
            only_types=only_types,
        )

    def scheduler_loop(self) -> SchedulerLoop:
        return SchedulerLoop(self.scheduler_service(), self.settings.scheduler_tick_sec)

    async def close(self) -> None:
        await self.engine.dispose()
