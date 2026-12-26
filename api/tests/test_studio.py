"""The studio files the pipeline copies into every run: template (1080x1920, self-hosted fonts, no internet)
and the runtime agent's instructions."""

import json
import re
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[2] / "studio"
TEMPLATE = STUDIO / "template"
AGENT = STUDIO / "agent"
TEXT_SUFFIXES = {".html", ".css", ".js", ".json"}


def _template_sources() -> list[Path]:
    return [
        p
        for p in TEMPLATE.rglob("*")
        if p.is_file() and p.suffix in TEXT_SUFFIXES and "vendor" not in p.parts and p.name != "CLAUDE.md"
    ]


def test_template_is_a_portrait_1080x1920_composition() -> None:
    html = (TEMPLATE / "index.html").read_text(encoding="utf-8")
    assert 'data-width="1080"' in html and 'data-height="1920"' in html
    assert 'data-composition-id="main"' in html and 'lang="ml"' in html
    package = json.loads((TEMPLATE / "package.json").read_text())
    assert re.search(r"hyperframes@\d+\.\d+\.\d+ render", package["scripts"]["render"])  # pinned


def test_template_loads_nothing_from_the_internet() -> None:
    offenders = [
        p.name
        for p in _template_sources()
        if re.search(r"https?://(?!hyperframes\.heygen\.com/schema)", p.read_text())
    ]
    # hyperframes.json names a registry URL for the CLI's own use; compositions never fetch it
    assert offenders == ["hyperframes.json"]


def test_malayalam_fonts_are_self_hosted_and_declared() -> None:
    css = (TEMPLATE / "fonts" / "fonts.css").read_text(encoding="utf-8")
    files = re.findall(r'url\("([^"]+\.woff2)"\)', css)
    assert len(files) == 4
    assert all((TEMPLATE / "fonts" / name).stat().st_size > 10_000 for name in files)
    assert {"Manjari", "Noto Sans Malayalam"} <= set(re.findall(r'font-family: "([^"]+)"', css))


def test_brand_css_has_the_slots_and_safe_area() -> None:
    css = (TEMPLATE / "brand.css").read_text(encoding="utf-8")
    for variable in ("--brand-primary", "--brand-secondary", "--brand-ground", "--brand-ink", "--brand-font"):
        assert variable in css
    assert "--safe-top: 250px" in css and "--safe-bottom: 400px" in css
    assert ".safe-guides" in css and "display: none" in css  # guides are off unless asked for


def test_caption_and_end_card_components_exist() -> None:
    assert ".reel-caption" in (TEMPLATE / "components" / "caption.css").read_text()
    assert ".reel-endcard" in (TEMPLATE / "components" / "caption.css").read_text()
    kit = (TEMPLATE / "components" / "caption.js").read_text()
    assert all(name in kit for name in ("caption(", "bar(", "endcard("))
    assert "Date.now" not in kit and "Math.random" not in kit  # renders must be deterministic


def test_agent_folder_has_instructions_commands_and_hyperframes_skills() -> None:
    assert "Malayalam reel studio" in (AGENT / "CLAUDE.md").read_text(encoding="utf-8")
    commands = {p.name for p in (AGENT / ".claude" / "commands").glob("*.md")}
    assert commands == {"write-script.md", "compose.md", "check-frames.md", "plan-week.md"}
    assert (AGENT / ".claude" / "skills" / "hyperframes" / "SKILL.md").is_file()
