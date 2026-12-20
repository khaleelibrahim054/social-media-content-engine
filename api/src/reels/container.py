"""Builds repositories, services and integrations; the only module that picks live or fake by mode."""

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from reels.auth.password_hasher import PasswordHasher
from reels.auth.rate_limiter import LoginRateLimiter
from reels.clock_protocol import Clock
from reels.config import Settings
from reels.constants.limits import HEALTH_DB_TIMEOUT_SEC
from reels.db.session import create_engine, create_session_factory
from reels.domain.auth_policy import AuthPolicy
from reels.repositories.health_repository import HealthRepository
from reels.repositories.unit_of_work import UnitOfWork
from reels.services.audit_service import AuditService
from reels.services.auth_service import AuthService
from reels.services.health_service import HealthService
from reels.services.role_service import RoleService
from reels.services.scenario_service import ScenarioService
from reels.services.user_service import UserService


class Container:
    def __init__(self, settings: Settings, clock: Clock, engine: AsyncEngine | None = None) -> None:
        self.settings = settings
        self.clock = clock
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

    async def close(self) -> None:
        await self.engine.dispose()
