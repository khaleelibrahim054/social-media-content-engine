from collections.abc import Iterable

from reels.constants.permissions import Permission, all_permissions


def effective_permissions(is_owner: bool, granted_keys: Iterable[str]) -> frozenset[Permission]:
    """The Owner holds the whole catalogue (so new permissions apply automatically); others hold what their
    roles grant. Keys that are no longer in the catalogue are ignored."""
    if is_owner:
        return all_permissions()
    known = {p.value: p for p in all_permissions()}
    return frozenset(known[key] for key in granted_keys if key in known)


def unknown_permission_keys(keys: Iterable[str]) -> list[str]:
    known = {p.value for p in all_permissions()}
    return sorted({key for key in keys if key not in known})
