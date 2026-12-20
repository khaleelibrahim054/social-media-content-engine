from reels.constants.limits import PASSWORD_MAX_LENGTH, PASSWORD_MIN_LENGTH


def password_error(password: str) -> str | None:
    """Locale key of the first password rule broken, or None when the password is acceptable."""
    if len(password) < PASSWORD_MIN_LENGTH:
        return "auth.password_too_short"
    if len(password) > PASSWORD_MAX_LENGTH:
        return "auth.password_too_long"
    return None
