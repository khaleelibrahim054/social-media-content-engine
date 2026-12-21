from datetime import datetime
from zoneinfo import ZoneInfo

LOCAL_FORMAT = "%Y-%m-%d %H:%M"


def format_local(moment: datetime, timezone: str) -> str:
    """`YYYY-MM-DD HH:mm` in the page's timezone."""
    return moment.astimezone(ZoneInfo(timezone)).strftime(LOCAL_FORMAT)
