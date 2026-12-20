from alembic import command

from reels.config import Settings
from tests.support.database import alembic_config


def test_migration_up_down_up(settings: Settings) -> None:
    cfg = alembic_config(settings.test_database_url)
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
