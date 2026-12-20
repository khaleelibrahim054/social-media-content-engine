from enum import StrEnum


class IntegrationMode(StrEnum):
    FAKE = "Fake"
    OFF = "Off"
    LIVE = "Live"


LABELS: dict[IntegrationMode, str] = {
    IntegrationMode.FAKE: "enum.integration_mode.fake",
    IntegrationMode.OFF: "enum.integration_mode.off",
    IntegrationMode.LIVE: "enum.integration_mode.live",
}
