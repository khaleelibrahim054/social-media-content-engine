from enum import StrEnum


class TelegramMessageKind(StrEnum):
    APPROVAL = "approval"
    REMINDER = "reminder"
    CHANGES_PROMPT = "changes_prompt"
    RESCHEDULE_MENU = "reschedule_menu"


LABELS: dict[TelegramMessageKind, str] = {
    TelegramMessageKind.APPROVAL: "enum.telegram_message_kind.approval",
    TelegramMessageKind.REMINDER: "enum.telegram_message_kind.reminder",
    TelegramMessageKind.CHANGES_PROMPT: "enum.telegram_message_kind.changes_prompt",
    TelegramMessageKind.RESCHEDULE_MENU: "enum.telegram_message_kind.reschedule_menu",
}
