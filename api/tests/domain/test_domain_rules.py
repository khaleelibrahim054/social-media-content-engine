from reels.constants.permissions import REVIEWER_PERMISSIONS, Permission, all_permissions
from reels.domain.email import is_valid_email, normalize_email
from reels.domain.passwords import password_error
from reels.domain.permissions import effective_permissions, unknown_permission_keys
from reels.domain.redaction import REDACTED, redact


def test_redaction_hides_secrets_at_any_depth() -> None:
    data = {
        "email": "a@b.c",
        "password": "x",
        "nested": {"api_key": "k", "ok": 1},
        "list": [{"csrf_token": "t"}],
    }
    assert redact(data) == {
        "email": "a@b.c",
        "password": REDACTED,
        "nested": {"api_key": REDACTED, "ok": 1},
        "list": [{"csrf_token": REDACTED}],
    }


def test_password_rules() -> None:
    assert password_error("short") == "auth.password_too_short"
    assert password_error("x" * 500) == "auth.password_too_long"
    assert password_error("long enough password") is None


def test_owner_holds_the_whole_catalogue_without_stored_grants() -> None:
    assert effective_permissions(True, []) == all_permissions() == frozenset(Permission)


def test_other_roles_only_hold_what_they_are_granted_and_unknown_keys_are_ignored() -> None:
    perms = effective_permissions(False, ["reels:view", "legacy:removed"])
    assert perms == {Permission.REELS_VIEW}
    assert unknown_permission_keys(["reels:view", "nope:nope"]) == ["nope:nope"]


def test_reviewer_permissions_match_the_spec() -> None:
    assert {p.value for p in REVIEWER_PERMISSIONS} == {
        "pages:view",
        "reels:view",
        "reels:approve",
        "reels:comment",
        "metrics:view",
    }


def test_email_helpers() -> None:
    assert normalize_email("  A@B.Com ") == "a@b.com"
    assert is_valid_email("a@b.co") and not is_valid_email("nope")
