from collections.abc import Callable
from types import TracebackType
from typing import Self

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from reels.clock_protocol import Clock
from reels.repositories.approval_token_repository import ApprovalTokenRepository
from reels.repositories.audit_repository import AuditRepository
from reels.repositories.job_repository import JobRepository
from reels.repositories.metrics_repository import MetricsRepository
from reels.repositories.page_repository import PageRepository
from reels.repositories.plan_repository import PlanRepository
from reels.repositories.reel_repository import ReelRepository
from reels.repositories.reset_token_repository import ResetTokenRepository
from reels.repositories.role_repository import RoleRepository
from reels.repositories.scene_audio_repository import SceneAudioRepository
from reels.repositories.session_repository import SessionRepository
from reels.repositories.settings_repository import SettingsRepository
from reels.repositories.telegram_link_repository import TelegramLinkRepository
from reels.repositories.telegram_message_repository import TelegramMessageRepository
from reels.repositories.user_repository import UserRepository


class UnitOfWork:
    """One database transaction. Everything a service writes — including its audit row — commits together.

    Leaving the block without `commit()` rolls back."""

    users: UserRepository
    roles: RoleRepository
    sessions: SessionRepository
    reset_tokens: ResetTokenRepository
    audit: AuditRepository
    pages: PageRepository
    plan_items: PlanRepository
    reels: ReelRepository
    jobs: JobRepository
    settings: SettingsRepository
    approval_tokens: ApprovalTokenRepository
    metrics: MetricsRepository
    scene_audio: SceneAudioRepository
    telegram_messages: TelegramMessageRepository
    telegram_links: TelegramLinkRepository

    def __init__(self, session_factory: async_sessionmaker[AsyncSession], clock: Clock) -> None:
        self._session_factory = session_factory
        self._clock = clock
        self._session: AsyncSession | None = None

    async def __aenter__(self) -> Self:
        session = self._session_factory()
        self._session = session
        self.users = UserRepository(session, self._clock)
        self.roles = RoleRepository(session, self._clock)
        self.sessions = SessionRepository(session, self._clock)
        self.reset_tokens = ResetTokenRepository(session, self._clock)
        self.audit = AuditRepository(session, self._clock)
        self.pages = PageRepository(session, self._clock)
        self.plan_items = PlanRepository(session, self._clock)
        self.reels = ReelRepository(session, self._clock)
        self.jobs = JobRepository(session, self._clock)
        self.settings = SettingsRepository(session, self._clock)
        self.approval_tokens = ApprovalTokenRepository(session, self._clock)
        self.metrics = MetricsRepository(session, self._clock)
        self.scene_audio = SceneAudioRepository(session, self._clock)
        self.telegram_messages = TelegramMessageRepository(session, self._clock)
        self.telegram_links = TelegramLinkRepository(session, self._clock)
        return self

    async def __aexit__(
        self, exc_type: type[BaseException] | None, exc: BaseException | None, tb: TracebackType | None
    ) -> None:
        assert self._session is not None
        await self._session.rollback()
        await self._session.close()

    async def commit(self) -> None:
        assert self._session is not None
        await self._session.commit()


UnitOfWorkFactory = Callable[[], UnitOfWork]
