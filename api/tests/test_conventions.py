"""Convention tests — the rules in CLAUDE.md, enforced. A red test is fixed in the code, never here.

Only the "Project settings" block may change, and every change is logged in docs/decisions.md.
"""

from __future__ import annotations

import ast
import enum
import importlib
import json
import pkgutil
import re
from pathlib import Path

import pytest

# ---- Project settings ----------------------------------------------------
API = Path(__file__).resolve().parents[1]
PKG = API / "src" / "reels"
PKG_NAME = "reels"
ALLOWED_TOP_LEVEL = {"src", "tests", "alembic", "scripts"}
ALLOWED_PACKAGES = {
    "auth", "bot", "constants", "db", "domain", "dtos", "enums", "integrations", "jobs", "locales",
    "repositories", "routers", "services",
}
CLOCK_FILE = "src/reels/clock.py"
CONFIG_FILE = "src/reels/config.py"
CONTAINER_FILE = "src/reels/container.py"
ENV_EXAMPLE = API / ".env.example"
LOCALE_FILE = PKG / "locales" / "en.json"
AUDIT_MODEL = "AuditLog"
AUDIT_REPOSITORY = "src/reels/repositories/audit_repository.py"
ROUTE_METHODS = {"get", "post", "put", "patch", "delete", "api_route"}
PERMISSION_MARKERS = ("require_permission(", "public_route")
LAYERS: dict[str, tuple[str, ...]] = {
    "src/reels/domain/": ("fastapi", "starlette", "sqlalchemy", "reels.db", "reels.routers", "reels.repositories",
                          "reels.services", "reels.integrations"),
    "src/reels/services/": ("fastapi", "starlette", "sqlalchemy", "reels.db", "reels.routers", "reels.bot"),
    "src/reels/routers/": ("sqlalchemy", "reels.repositories", "reels.db"),
    "src/reels/bot/": ("sqlalchemy", "reels.repositories", "reels.db", "fastapi"),
    "src/reels/jobs/": ("sqlalchemy", "reels.db", "fastapi", "reels.routers"),
    "src/reels/repositories/": ("fastapi", "starlette", "reels.services", "reels.routers"),
}
BASELINE: dict[str, list[str]] = {}  # new repo: must stay empty
# --------------------------------------------------------------------------


def _files() -> list[Path]:
    if not PKG.exists():
        return []
    return sorted(p for p in PKG.rglob("*.py") if "__pycache__" not in p.parts)


FILES = _files()
_cache: dict[Path, ast.Module] = {}


def rel(p: Path) -> str:
    return p.relative_to(API).as_posix()


def tree(p: Path) -> ast.Module:
    if p not in _cache:
        _cache[p] = ast.parse(p.read_text(encoding="utf-8"), filename=str(p))
    return _cache[p]


def module_name(p: Path) -> str:
    parts = list(p.relative_to(API / "src").with_suffix("").parts)
    if parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)


def imports(p: Path) -> list[str]:
    """Absolute module names imported by a file (relative imports resolved)."""
    out: list[str] = []
    pkg_parts = module_name(p).split(".")
    if p.name != "__init__.py":
        pkg_parts = pkg_parts[:-1]
    for node in ast.walk(tree(p)):
        if isinstance(node, ast.Import):
            out += [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = pkg_parts[: len(pkg_parts) - (node.level - 1)]
                mod = ".".join(base + ([node.module] if node.module else []))
            else:
                mod = node.module or ""
            out.append(mod)
            out += [f"{mod}.{a.name}" for a in node.names]
    return out


def check(rule: str, offenders: list[str]) -> None:
    base = BASELINE.get(rule, [])
    found = sorted(set(offenders))
    new = [o for o in found if o not in base]
    fixed = [b for b in base if b not in found]
    assert not new, f"{rule}: {new}"
    assert not fixed, f"fixed — remove from BASELINE[{rule!r}]: {fixed}"


# ---- backend -------------------------------------------------------------

def _is_contract(cls: ast.ClassDef) -> bool:
    names = {ast.unparse(b).split(".")[-1].split("[")[0] for b in cls.bases}
    meta = any(k.arg == "metaclass" and "ABCMeta" in ast.unparse(k.value) for k in cls.keywords)
    return bool(names & {"Protocol", "ABC"}) or meta


def _trivial(fn: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    body = [s for s in fn.body if not (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant))]
    return all(
        isinstance(s, ast.Pass)
        or (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant) and s.value.value is Ellipsis)
        or (isinstance(s, ast.Raise) and "NotImplementedError" in ast.unparse(s))
        for s in body
    )


def test_contracts_never_share_a_file_with_an_implementation() -> None:
    bad = []
    for p in FILES:
        classes = [n for n in tree(p).body if isinstance(n, ast.ClassDef)]
        if not any(_is_contract(c) for c in classes):
            continue
        for c in classes:
            if _is_contract(c):
                continue
            methods = [m for m in c.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))]
            if any(not _trivial(m) for m in methods):
                bad.append(f"{rel(p)}::{c.name}")
    check("contract per file", bad)


def test_layering() -> None:
    bad = []
    for p in FILES:
        r = rel(p)
        for prefix, banned in LAYERS.items():
            if not r.startswith(prefix):
                continue
            for i in imports(p):
                if any(i == b or i.startswith(b + ".") for b in banned):
                    bad.append(f"{r} → {i}")
    check("layering", bad)


def test_live_and_fake_integrations_only_wired_by_the_container() -> None:
    pattern = re.compile(rf"^{PKG_NAME}\.integrations\.(\w+)\.(live|fake)\b")
    bad = []
    for p in FILES:
        r = rel(p)
        if r == CONTAINER_FILE:
            continue
        for i in imports(p):
            m = pattern.match(i)
            if m and not r.startswith(f"src/reels/integrations/{m.group(1)}/"):
                bad.append(f"{r} → {i}")
    check("integrations wired by container", bad)


def test_every_route_declares_its_permission() -> None:
    bad = []
    for p in FILES:
        if not rel(p).startswith("src/reels/routers/"):
            continue
        for fn in ast.walk(tree(p)):
            if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            routes = [
                d for d in fn.decorator_list
                if isinstance(d, ast.Call) and isinstance(d.func, ast.Attribute) and d.func.attr in ROUTE_METHODS
            ]
            if not routes:
                continue
            text = " ".join(ast.unparse(d) for d in fn.decorator_list) + " " + ast.unparse(fn.args)
            if not any(m in text for m in PERMISSION_MARKERS):
                bad.append(f"{rel(p)}::{fn.name}")
    check("route permission", bad)


def test_never_reads_the_system_clock_directly() -> None:
    bad = []
    for p in FILES:
        if rel(p) == CLOCK_FILE:
            continue
        for node in ast.walk(tree(p)):
            if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)):
                continue
            owner = ast.unparse(node.func.value)
            attr = node.func.attr
            if (attr in {"now", "utcnow", "today"} and owner.split(".")[-1] in {"datetime", "date"}) or (
                attr == "time" and owner == "time"
            ):
                bad.append(f"{rel(p)}:{node.lineno}")
    check("clock", bad)


def test_environment_read_only_by_the_config_schema() -> None:
    bad = []
    for p in FILES:
        if rel(p) == CONFIG_FILE:
            continue
        src = p.read_text(encoding="utf-8")
        if re.search(r"\bos\.environ\b|\bos\.getenv\(|\bgetenv\(", src):
            bad.append(rel(p))
    check("env only in config", bad)


def test_every_setting_is_in_env_example() -> None:
    config = API / CONFIG_FILE
    assert config.exists(), f"missing {CONFIG_FILE}"
    assert ENV_EXAMPLE.exists(), "missing api/.env.example"
    example = ENV_EXAMPLE.read_text(encoding="utf-8")
    fields: list[str] = []
    for node in ast.walk(tree(config)):
        if isinstance(node, ast.ClassDef) and any("BaseSettings" in ast.unparse(b) for b in node.bases):
            fields += [s.target.id for s in node.body if isinstance(s, ast.AnnAssign) and isinstance(s.target, ast.Name)]
    assert fields, "no BaseSettings fields found in config.py"
    missing = [f.upper() for f in fields if not re.search(rf"^{f.upper()}=", example, re.M)]
    check("settings in .env.example", missing)


def test_only_known_folders() -> None:
    top = {d.name for d in API.iterdir() if d.is_dir() and not d.name.startswith((".", "__"))}
    pkgs = {d.name for d in PKG.iterdir() if d.is_dir() and not d.name.startswith((".", "__"))} if PKG.exists() else set()
    check("known folders", sorted((top - ALLOWED_TOP_LEVEL) | {f"src/reels/{d}" for d in pkgs - ALLOWED_PACKAGES}))


def test_no_sequential_keys() -> None:
    bad = []
    for p in FILES:
        if not rel(p).startswith("src/reels/db/"):
            continue
        for node in ast.walk(tree(p)):
            if not isinstance(node, ast.Call):
                continue
            text = ast.unparse(node)
            if "autoincrement=True" in text or text.startswith("Identity(") or (
                "primary_key=True" in text and re.search(r"\b(Integer|BigInteger|SmallInteger)\b", text)
            ):
                bad.append(f"{rel(p)}:{node.lineno}")
    check("uuid keys", bad)


def test_audit_log_is_never_updated_or_deleted() -> None:
    bad = []
    for p in FILES:
        r = rel(p)
        for node in ast.walk(tree(p)):
            if not isinstance(node, ast.Call):
                continue
            name = ast.unparse(node.func).split(".")[-1]
            if name in {"update", "delete"} and node.args and ast.unparse(node.args[0]) == AUDIT_MODEL:
                bad.append(f"{r}:{node.lineno}")
            if r == AUDIT_REPOSITORY and name in {"delete", "merge", "update"}:
                bad.append(f"{r}:{node.lineno}")
    check("audit append-only", bad)


# ---- enums and locales ---------------------------------------------------

def _locale() -> dict[str, str]:
    assert LOCALE_FILE.exists(), f"missing {rel(LOCALE_FILE)}"
    return json.loads(LOCALE_FILE.read_text(encoding="utf-8"))


def test_locale_sorted_and_never_blank() -> None:
    data = _locale()
    keys = list(data)
    assert keys == sorted(keys), "locale keys must be sorted"
    check("locale blanks", [k for k, v in data.items() if not str(v).strip()])


def test_every_locale_key_used_in_code_exists() -> None:
    data = _locale()
    pattern = re.compile(r"""(?:Err\(|error_key\s*=\s*|message_key\s*=\s*)\s*["']([a-z0-9_]+\.[a-z0-9_.]+)["']""")
    used = {m for p in FILES for m in pattern.findall(p.read_text(encoding="utf-8"))}
    check("locale keys exist", sorted(k for k in used if k not in data))


def test_every_enum_has_labels_that_exist() -> None:
    enums_dir = PKG / "enums"
    if not enums_dir.exists():
        pytest.skip("no enums package yet")
    data = _locale()
    bad = []
    for info in pkgutil.iter_modules([str(enums_dir)]):
        mod = importlib.import_module(f"{PKG_NAME}.enums.{info.name}")
        classes = [
            v for v in vars(mod).values()
            if isinstance(v, type) and issubclass(v, enum.Enum) and v.__module__ == mod.__name__
        ]
        if len(classes) != 1:
            bad.append(f"enums/{info.name}.py: one enum per file (found {len(classes)})")
            continue
        labels = getattr(mod, "LABELS", None)
        if not isinstance(labels, dict):
            bad.append(f"enums/{info.name}.py: missing LABELS")
            continue
        for member in classes[0]:
            key = labels.get(member)
            if key is None:
                bad.append(f"{classes[0].__name__}.{member.name}: no label")
            elif key not in data:
                bad.append(f"{classes[0].__name__}.{member.name}: label key {key!r} not in locale")
    check("enum labels", bad)
