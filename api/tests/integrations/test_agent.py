import json
from pathlib import Path

from reels.integrations.agent.fake import FakeAgent


def _j(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


async def test_write_script_is_valid(tmp_path: Path) -> None:
    (tmp_path / "brief.json").write_text(json.dumps({"title": "t", "hook": "h"}))
    (tmp_path / "page.json").write_text(
        json.dumps({"voice": {"default_emotion": "happy"}, "hashtags_base": ["a"]})
    )
    agent = FakeAgent()
    run = await agent.run("/write-script", tmp_path, 60)
    assert run.ok and run.cost_usd == 0.0 and run.turns == 1
    json.loads(run.output)
    s = _j(tmp_path / "script.json")
    assert 3 <= len(s["scenes"]) <= 8 and len(s["caption"]) <= 2000
    assert (
        s["hashtags"][0] == "#a"
        and len(s["hashtags"]) <= 15
        and all(h.startswith("#") for h in s["hashtags"])
    )
    for sc in s["scenes"]:
        assert len(sc["voiceover"]) <= 220 and len(sc["on_screen_text"]) <= 40
        assert sc["emotion"] == "happy" and sc["style"] is None
    assert not (tmp_path / "CHANGES.md").exists()
    assert agent.calls == [("/write-script", tmp_path)]


async def test_write_script_defaults_without_inputs(tmp_path: Path) -> None:
    run = await FakeAgent().run("/write-script", tmp_path, 60)
    assert run.ok
    assert _j(tmp_path / "script.json")["scenes"][0]["emotion"] == "neutral"


async def test_feedback_changes_scene_one(tmp_path: Path) -> None:
    await FakeAgent().run("/write-script", tmp_path, 60)
    before = _j(tmp_path / "script.json")["scenes"][0]["voiceover"]
    (tmp_path / "feedback.json").write_text(json.dumps([{"comment": "make the hook shorter please"}]))
    await FakeAgent().run("/write-script", tmp_path, 60)
    after = _j(tmp_path / "script.json")["scenes"][0]["voiceover"]
    assert after != before and "make the hook shorter"[:20] in after
    assert "make the hook shorter" in (tmp_path / "CHANGES.md").read_text()


async def test_compose_and_check_frames(tmp_path: Path) -> None:
    agent = FakeAgent()
    assert (await agent.run("/compose", tmp_path, 60)).ok
    html = (tmp_path / "composition" / "index.html").read_text()
    assert "1080" in html and "1920" in html
    assert not (tmp_path / "CHANGES.md").exists()
    (tmp_path / "feedback.json").write_text(json.dumps([{"comment": "x"}]))
    await agent.run("/compose", tmp_path, 60)
    assert (tmp_path / "CHANGES.md").exists()
    assert (await agent.run("/check-frames", tmp_path, 60)).ok
    assert _j(tmp_path / "check.json") == {"ok": True, "problems": []}


async def test_plan_week(tmp_path: Path) -> None:
    slots = [{"id": f"s{i}", "starts_at": "2026-01-01T00:00:00Z", "local": "x"} for i in range(5)]
    (tmp_path / "slots.json").write_text(json.dumps(slots))
    (tmp_path / "page.json").write_text(json.dumps({"name": "Page"}))
    assert (await FakeAgent().run("/plan-week", tmp_path, 60)).ok
    plan = _j(tmp_path / "plan.json")
    assert [p["slot_id"] for p in plan] == ["s0", "s1", "s2"]
    assert all(p["length_sec"] == 30 and p["title"] for p in plan)


async def test_unknown_command(tmp_path: Path) -> None:
    run = await FakeAgent().run("/nope", tmp_path, 60)
    assert not run.ok and run.output == "unknown command"
