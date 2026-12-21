import json
from pathlib import Path
from typing import Any

from reels.integrations.agent.models import AgentRun

HTML = (
    '<!doctype html><html><head><meta charset="utf-8"><title>reel</title></head>'
    '<body><div id="root" data-width="1080" data-height="1920" '
    'style="width:1080px;height:1920px"></div></body></html>'
)


def _read(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


class FakeAgent:
    """Deterministic stand-in for the Claude Code runtime agent."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, Path]] = []

    async def run(self, command: str, workdir: Path, timeout_sec: int) -> AgentRun:
        self.calls.append((command, workdir))
        name = command.strip().split()[0] if command.strip() else ""
        handler = {
            "/write-script": self._write_script,
            "/compose": self._compose,
            "/check-frames": self._check_frames,
            "/plan-week": self._plan_week,
        }.get(name)
        if handler is None:
            return AgentRun(ok=False, output="unknown command", cost_usd=None, turns=None)
        files = handler(workdir)
        return AgentRun(ok=True, output=json.dumps({"files": files}), cost_usd=0.0, turns=1)

    @staticmethod
    def _feedback(workdir: Path) -> list[Any]:
        data = _read(workdir / "feedback.json", [])
        return data if isinstance(data, list) else []

    @staticmethod
    def _comment(item: Any) -> str:
        if isinstance(item, dict):
            return str(item.get("comment") or item.get("text") or item.get("body") or "")
        return str(item)

    def _write_changes(self, workdir: Path, feedback: list[Any]) -> None:
        lines = ["# Changes", ""] + [f"- {self._comment(i)}" for i in feedback]
        (workdir / "CHANGES.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    def _write_script(self, workdir: Path) -> list[str]:
        workdir.mkdir(parents=True, exist_ok=True)
        brief = _read(workdir / "brief.json", {})
        page = _read(workdir / "page.json", {})
        title = str(brief.get("title") or "പുതിയ റീൽ")[:80]
        hook = str(brief.get("hook") or "ഇത് നിങ്ങൾ അറിഞ്ഞിരിക്കണം")[:80]
        topic = str(brief.get("topic") or "ഇന്നത്തെ വിശേഷം")[:60]
        emotion = str((page.get("voice") or {}).get("default_emotion") or "neutral")
        base = [str(h) for h in (page.get("hashtags_base") or [])]
        tags = [h if h.startswith("#") else f"#{h}" for h in base if h.strip()]
        tags = (tags + ["#malayalam", "#reels"])[:15]
        scene1 = f"{hook}. {topic} ഇന്ന് നമുക്ക് നോക്കാം."
        feedback = self._feedback(workdir)
        if feedback:
            scene1 = f"{scene1} മാറ്റം: {self._comment(feedback[-1])[:20]}"
        texts = [
            (scene1, hook[:40]),
            (f"{topic} വളരെ ലളിതമാണ്, ശ്രദ്ധിച്ചു കേൾക്കൂ.", topic[:40]),
            ("ഇഷ്ടപ്പെട്ടെങ്കിൽ ഷെയർ ചെയ്യൂ, ഫോളോ ചെയ്യൂ.", "ഫോളോ ചെയ്യൂ"),
        ]
        scenes = [
            {
                "n": i,
                "voiceover": vo[:220],
                "emotion": emotion,
                "style": None,
                "on_screen_text": osd[:40],
                "visual": f"scene {i} visual",
            }
            for i, (vo, osd) in enumerate(texts, start=1)
        ]
        script = {"title": title, "caption": f"{title} - {hook}"[:2000], "hashtags": tags, "scenes": scenes}
        (workdir / "script.json").write_text(
            json.dumps(script, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        files = ["script.json"]
        if feedback:
            self._write_changes(workdir, feedback)
            files.append("CHANGES.md")
        return files

    def _compose(self, workdir: Path) -> list[str]:
        workdir.mkdir(parents=True, exist_ok=True)
        (workdir / "composition").mkdir(parents=True, exist_ok=True)
        (workdir / "composition" / "index.html").write_text(HTML, encoding="utf-8")
        files = ["composition/index.html"]
        feedback = self._feedback(workdir)
        if feedback:
            self._write_changes(workdir, feedback)
            files.append("CHANGES.md")
        return files

    def _check_frames(self, workdir: Path) -> list[str]:
        workdir.mkdir(parents=True, exist_ok=True)
        (workdir / "check.json").write_text(json.dumps({"ok": True, "problems": []}), encoding="utf-8")
        return ["check.json"]

    def _plan_week(self, workdir: Path) -> list[str]:
        workdir.mkdir(parents=True, exist_ok=True)
        slots = _read(workdir / "slots.json", [])
        page = _read(workdir / "page.json", {})
        name = str(page.get("name") or "page")
        plan = [
            {
                "title": f"{name} reel {i}",
                "goal": "engage",
                "hook": "ഇത് കണ്ടോ?",
                "length_sec": 30,
                "topic": f"topic {i}",
                "slot_id": slot["id"],
            }
            for i, slot in enumerate(slots[:3], start=1)
        ]
        (workdir / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
        return ["plan.json"]
