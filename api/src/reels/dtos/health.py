from pydantic import BaseModel

from reels.enums.health_status import HealthStatus


class HealthDto(BaseModel):
    status: HealthStatus
