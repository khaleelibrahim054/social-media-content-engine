import re


def matches(pattern: str, value: str) -> bool:
    """True when the whole `value` fits the regular expression `pattern`."""
    return re.fullmatch(pattern, value) is not None
