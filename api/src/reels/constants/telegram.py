"""Telegram wire constants: callback prefix and the commands the bot understands."""

from enum import StrEnum

CALLBACK_PREFIX = "a:"  # callback data is `a:<token>` (Telegram allows 64 bytes)


class BotCommand(StrEnum):
    START = "/start"
    HELP = "/help"
    STATUS = "/status"
    QUEUE = "/queue"
    COMMENT = "/comment"
    LINK = "/link"


class UpdateKind(StrEnum):
    """What kind of update an audit row about the bot refers to."""

    CALLBACK = "callback"
    TEXT = "text"
