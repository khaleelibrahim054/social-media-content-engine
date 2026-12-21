import uuid

from reels.constants.limits import JOB_SKIP_KEYS
from reels.dtos.job import JobDto
from reels.jobs.errors import JobPermanentError
from reels.messages import message_for
from reels.result import Err, Result


def uuid_of(job: JobDto, key: str) -> uuid.UUID:
    try:
        return uuid.UUID(str(job.payload[key]))
    except (KeyError, ValueError) as error:
        raise JobPermanentError(f"job payload has no valid {key}") from error


def ensure_ok[T](result: Result[T]) -> None:
    """An `Err` ends the job: "skipped" keys are a quiet success, any other is a final failure."""
    if isinstance(result, Err) and result.error_key not in JOB_SKIP_KEYS:
        raise JobPermanentError(message_for(result.error_key))
