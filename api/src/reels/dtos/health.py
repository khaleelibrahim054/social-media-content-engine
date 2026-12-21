from pydantic import BaseModel

from reels.enums.health_status import HealthStatus
from reels.enums.integration_mode import IntegrationMode


class HealthDto(BaseModel):
    status: HealthStatus


class IntegrationHealthDto(BaseModel):
    name: str
    mode: IntegrationMode
