"""How each job type runs: timeout, attempts, backoff and concurrency (from settings)."""

from dataclasses import dataclass

from reels.constants.limits import JOB_BACKOFF_MAX_SEC
from reels.enums.job_type import JobType

GENERATION_TYPES = (JobType.GENERATE_REEL, JobType.REGENERATE_REEL)


@dataclass(frozen=True, slots=True)
class JobPolicy:
    timeout_sec: int
    max_attempts: int


@dataclass(frozen=True, slots=True)
class JobPolicies:
    job_timeout_sec: int
    generate_timeout_sec: int
    publish_timeout_sec: int
    max_attempts: int
    backoff_base_sec: int
    generate_concurrency: int

    def policy(self, job_type: JobType) -> JobPolicy:
        if job_type in GENERATION_TYPES or job_type is JobType.PLAN_WEEK:
            timeout = self.generate_timeout_sec
        elif job_type is JobType.PUBLISH_REEL:
            timeout = self.publish_timeout_sec
        else:
            timeout = self.job_timeout_sec
        return JobPolicy(timeout_sec=timeout, max_attempts=self.max_attempts)

    def backoff_sec(self, attempts: int) -> int:
        """Delay before the next try after `attempts` failures: base × 2^(attempts-1), capped."""
        return min(self.backoff_base_sec * 2 ** max(attempts - 1, 0), JOB_BACKOFF_MAX_SEC)

    def saturated_types(self, running_generation: int) -> tuple[JobType, ...]:
        """Types that must not be claimed now because their concurrency limit is reached."""
        return GENERATION_TYPES if running_generation >= self.generate_concurrency else ()
