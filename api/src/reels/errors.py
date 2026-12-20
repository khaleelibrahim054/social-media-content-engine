from reels.constants.error_statuses import DEFAULT_ERROR_STATUS, ERROR_STATUS_BY_SUFFIX
from reels.result import Err, Ok, Result


class ApiError(Exception):
    """Raised by routers and auth dependencies; rendered as `{"errorKey", "message"}` with a 4xx status."""

    def __init__(self, error_key: str) -> None:
        super().__init__(error_key)
        self.error_key = error_key

    @property
    def status_code(self) -> int:
        last = self.error_key.rsplit(".", 1)[-1]
        if last in ERROR_STATUS_BY_SUFFIX:
            return ERROR_STATUS_BY_SUFFIX[last]
        ends = [s for s in ERROR_STATUS_BY_SUFFIX if last.endswith(f"_{s}")]
        return ERROR_STATUS_BY_SUFFIX[max(ends, key=len)] if ends else DEFAULT_ERROR_STATUS


def unwrap[T](result: Result[T]) -> T:
    """The value of an `Ok`; an `Err` becomes an `ApiError` (so routers stay one line)."""
    match result:
        case Ok(value):
            return value
        case Err(error_key):
            raise ApiError(error_key)
