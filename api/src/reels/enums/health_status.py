from enum import StrEnum


class HealthStatus(StrEnum):
    OK = "ok"
    ERROR = "error"


LABELS: dict[HealthStatus, str] = {
    HealthStatus.OK: "enum.health_status.ok",
    HealthStatus.ERROR: "enum.health_status.error",
}
