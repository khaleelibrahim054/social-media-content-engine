"""The deployment pack stays consistent with the code: worker split, env keys, runbook files."""

import re
from pathlib import Path

from reels.config import Settings
from reels.domain.job_policy import GENERATION_TYPES
from reels.enums.job_type import JobType

ROOT = Path(__file__).resolve().parents[2]
DEPLOY = ROOT / "deploy"
COMPOSE_ONLY_KEYS = {"POSTGRES_PASSWORD"}
TTS_SERVER_ENV_EXAMPLE = ROOT / "tts-server" / ".env.example"
STUDIO_TYPES = {*GENERATION_TYPES, JobType.PLAN_WEEK}


def _types_after(text: str, marker: str) -> set[JobType]:
    block = text[text.index(marker) :]
    match = re.search(r'"--types",\s*"([^"]+)"', block)
    assert match, f"no --types after {marker}"
    return {JobType(name) for name in match.group(1).split(",")}


def test_every_job_type_is_run_by_exactly_one_worker() -> None:
    compose = (DEPLOY / "docker-compose.prod.yml").read_text()
    general = _types_after(compose, "\n  worker:")
    studio = set(
        JobType(name)
        for name in re.search(r'"--types", "([^"]+)"', (DEPLOY / "studio-runner.Dockerfile").read_text())
        .group(1)
        .split(",")  # type: ignore[union-attr]
    )
    assert studio == STUDIO_TYPES
    assert general.isdisjoint(studio)
    assert general | studio == set(JobType)


def test_deploy_env_example_keys_are_known() -> None:
    tts_keys = set(re.findall(r"^([A-Z][A-Z0-9_]*)=", TTS_SERVER_ENV_EXAMPLE.read_text(), re.MULTILINE))
    known = {name.upper() for name in Settings.model_fields} | COMPOSE_ONLY_KEYS | tts_keys
    keys = set(re.findall(r"^([A-Z][A-Z0-9_]*)=", (DEPLOY / ".env.example").read_text(), re.MULTILINE))
    assert keys - known == set()


def test_deploy_env_example_holds_live_modes_and_no_secret_values() -> None:
    text = (DEPLOY / ".env.example").read_text()
    assert "_MODE=Fake" not in text
    for secret in (
        "POSTGRES_PASSWORD",
        "APP_SECRET_KEY",
        "APP_ENCRYPTION_KEY",
        "HF_TOKEN",
        "GOOGLE_TTS_API_KEY",
        "TELEGRAM_BOT_TOKEN",
    ):
        assert re.search(rf"^{secret}=$", text, re.MULTILINE), secret


def test_the_pack_has_every_file_the_runbook_names() -> None:
    names = [
        "api.Dockerfile",
        "studio-runner.Dockerfile",
        "tts-server.Dockerfile",
        "dashboard.Dockerfile",
        "docker-compose.prod.yml",
        "docker-compose.fake.yml",
        "Caddyfile",
        "backup.sh",
        "smoke.sh",
        ".env.example",
    ]
    for name in names:
        assert (DEPLOY / name).is_file(), name
    assert (ROOT / "Makefile").is_file()
    assert (ROOT / "docs" / "deployment.md").is_file()
    runbook = (ROOT / "docs" / "deployment.md").read_text()
    for target in ("up", "down", "logs", "migrate", "create-admin", "backup", "smoke"):
        assert re.search(rf"^{target}:", (ROOT / "Makefile").read_text(), re.MULTILINE), target
    assert "make smoke" in runbook and "deploy/.env.example" in runbook


def test_tts_provider_is_chosen_in_env_and_passed_to_the_build() -> None:
    assert re.search(r"^TTS_PROVIDER=(mozhi|google)$", (DEPLOY / ".env.example").read_text(), re.M)
    assert "TTS_PROVIDER: ${TTS_PROVIDER:-mozhi}" in (DEPLOY / "docker-compose.prod.yml").read_text()
    assert (
        'uv sync --frozen --no-dev --extra "$TTS_PROVIDER"' in (DEPLOY / "tts-server.Dockerfile").read_text()
    )
