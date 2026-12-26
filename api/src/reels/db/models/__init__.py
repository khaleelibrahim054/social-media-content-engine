"""Importing this package registers every model on `Base.metadata` (Alembic autogenerate needs it)."""

from reels.db.models.app_setting import AppSetting
from reels.db.models.approval_token import ApprovalToken
from reels.db.models.audit_log import AuditLog
from reels.db.models.feedback import Feedback
from reels.db.models.job import Job
from reels.db.models.metric_snapshot import MetricSnapshot
from reels.db.models.page import Page
from reels.db.models.password_reset_token import PasswordResetToken
from reels.db.models.plan_item import PlanItem
from reels.db.models.posting_slot import PostingSlot
from reels.db.models.reel import Reel
from reels.db.models.reel_version import ReelVersion
from reels.db.models.role import Role
from reels.db.models.role_permission import RolePermission
from reels.db.models.scene_audio_cache import SceneAudioCache
from reels.db.models.session import Session
from reels.db.models.telegram_link_code import TelegramLinkCode
from reels.db.models.telegram_message import TelegramMessage
from reels.db.models.user import User
from reels.db.models.user_role import UserRole

__all__ = [
    "AppSetting",
    "ApprovalToken",
    "AuditLog",
    "Feedback",
    "Job",
    "MetricSnapshot",
    "Page",
    "PasswordResetToken",
    "PlanItem",
    "PostingSlot",
    "Reel",
    "ReelVersion",
    "Role",
    "RolePermission",
    "SceneAudioCache",
    "Session",
    "TelegramLinkCode",
    "TelegramMessage",
    "User",
    "UserRole",
]
