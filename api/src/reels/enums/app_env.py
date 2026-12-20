from enum import StrEnum


class AppEnv(StrEnum):
    LOCAL = "Local"
    DEVELOPMENT = "Development"
    TESTING = "Testing"
    STAGING = "Staging"
    PRODUCTION = "Production"


LABELS: dict[AppEnv, str] = {
    AppEnv.LOCAL: "enum.app_env.local",
    AppEnv.DEVELOPMENT: "enum.app_env.development",
    AppEnv.TESTING: "enum.app_env.testing",
    AppEnv.STAGING: "enum.app_env.staging",
    AppEnv.PRODUCTION: "enum.app_env.production",
}
