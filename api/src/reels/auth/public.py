def public_route() -> None:
    """Marks a route that needs no sign-in. The convention test requires every route to declare either this or
    `require_permission(...)` (added with auth in Phase 1)."""
