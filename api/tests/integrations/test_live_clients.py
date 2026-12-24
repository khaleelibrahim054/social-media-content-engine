"""Live agent, renderer and TTS clients — against fake executables and mocked HTTP, never a real service."""

import asyncio
import json
import os
import stat
import time
from pathlib import Path

import httpx
import pytest

from reels.integrations.agent.live import LiveAgent
from reels.integrations.errors import IntegrationError
from reels.integrations.renderer.live import LiveRenderer
from reels.integrations.tts.live import LiveTts


def _script(directory: Path, name: str, body: str) -> dict[str, str]:
    directory.mkdir(exist_ok=True)
    path = directory / name
    path.write_text("#!/usr/bin/env bash\n" + body)
    path.chmod(path.stat().st_mode | stat.S_IEXEC)
    return {"PATH": f"{directory}:{os.environ['PATH']}", "CLAUDE_CODE_OAUTH_TOKEN": "tok"}


async def test_agent_ok_reads_cost_and_turns_and_passes_the_arguments(tmp_path: Path) -> None:
    env = _script(
        tmp_path / "bin",
        "claude",
        'echo "$@" > args.txt; echo "$CLAUDE_CODE_OAUTH_TOKEN" > token.txt; '
        'echo \'{"result":"done","total_cost_usd":0.12,"num_turns":4,"is_error":false}\'\n',
    )
    work = tmp_path / "work"
    work.mkdir()
    run = await LiveAgent(env, 40).run("/write-script", work, 30)
    assert run.ok and run.cost_usd == 0.12 and run.turns == 4
    args = (work / "args.txt").read_text()
    assert args.startswith("-p /write-script --output-format json --dangerously-skip-permissions")
    assert "--max-turns 40" in args and (work / "token.txt").read_text().strip() == "tok"


async def test_agent_non_zero_exit_is_a_failed_run(tmp_path: Path) -> None:
    env = _script(tmp_path / "bin", "claude", "echo boom >&2; exit 3\n")
    run = await LiveAgent(env, 5).run("/compose", tmp_path, 30)
    assert not run.ok and "exit code 3" in run.output and "boom" in run.output


async def test_agent_invalid_json_is_a_failed_run(tmp_path: Path) -> None:
    env = _script(tmp_path / "bin", "claude", "echo 'not json'\n")
    run = await LiveAgent(env, 5).run("/compose", tmp_path, 30)
    assert not run.ok and "not valid JSON" in run.output


async def test_agent_error_result_is_a_failed_run(tmp_path: Path) -> None:
    env = _script(tmp_path / "bin", "claude", 'echo \'{"is_error":true,"result":"max turns"}\'\n')
    assert not (await LiveAgent(env, 5).run("/compose", tmp_path, 30)).ok


async def test_agent_timeout_kills_the_whole_process_group(tmp_path: Path) -> None:
    env = _script(tmp_path / "bin", "claude", f'sleep 60 & echo $! > "{tmp_path}/child.pid"; wait\n')
    started = time.monotonic()
    run = await LiveAgent(env, 5).run("/compose", tmp_path, 1)
    assert not run.ok and "timed out" in run.output and time.monotonic() - started < 15
    child = int((tmp_path / "child.pid").read_text())
    await asyncio.sleep(0.3)
    with pytest.raises(ProcessLookupError):
        os.kill(child, 0)


async def test_agent_missing_executable(tmp_path: Path) -> None:
    run = await LiveAgent({"PATH": str(tmp_path)}, 5, executable="claude-nope").run("/x", tmp_path, 5)
    assert not run.ok and "not found" in run.output


async def test_renderer_runs_npm_render_in_the_project(tmp_path: Path) -> None:
    env = _script(
        tmp_path / "bin",
        "npm",
        'echo "$@" > args.txt; pwd > cwd.txt; out="$6"; echo video > "$out"\n',
    )
    project = tmp_path / "project"
    project.mkdir()
    out = tmp_path / "out" / "reel.mp4"
    await LiveRenderer(env, 30).render(project, out)
    assert out.read_text().strip() == "video"
    assert (project / "args.txt").read_text().startswith("run render --silent -- --output ")
    assert (project / "cwd.txt").read_text().strip() == str(project)


async def test_renderer_failure_timeout_and_missing_output(tmp_path: Path) -> None:
    project = tmp_path / "p"
    project.mkdir()
    fail = _script(tmp_path / "b1", "npm", "echo chrome crashed >&2; exit 2\n")
    with pytest.raises(IntegrationError, match="chrome crashed"):
        await LiveRenderer(fail, 30).render(project, tmp_path / "o.mp4")
    slow = _script(tmp_path / "b2", "npm", "sleep 30\n")
    with pytest.raises(IntegrationError, match="timed out"):
        await LiveRenderer(slow, 1).render(project, tmp_path / "o.mp4")
    silent = _script(tmp_path / "b3", "npm", "exit 0\n")
    with pytest.raises(IntegrationError, match="no file"):
        await LiveRenderer(silent, 30).render(project, tmp_path / "o.mp4")


async def test_tts_posts_to_the_server_and_returns_the_wav() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, content=b"RIFFwav", headers={"content-type": "audio/wav"})

    tts = LiveTts("http://tts:8100/", 5, httpx.MockTransport(handler))
    assert await tts.synthesize("ഹലോ", "Thara", "happy", None) == b"RIFFwav"
    assert str(seen[0].url) == "http://tts:8100/synthesize"
    assert json.loads(seen[0].content) == {"text": "ഹലോ", "voice": "Thara", "emotion": "happy", "style": None}


async def test_tts_errors_become_integration_errors() -> None:
    def unprocessable(request: httpx.Request) -> httpx.Response:
        return httpx.Response(422, json={"detail": "unknown voice"})

    def down(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused")

    def empty(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"")

    with pytest.raises(IntegrationError, match="422"):
        await LiveTts("http://t", 5, httpx.MockTransport(unprocessable)).synthesize("a", "v", "e", None)
    with pytest.raises(IntegrationError, match="not reachable"):
        await LiveTts("http://t", 5, httpx.MockTransport(down)).synthesize("a", "v", "e", None)
    with pytest.raises(IntegrationError, match="no audio"):
        await LiveTts("http://t", 5, httpx.MockTransport(empty)).synthesize("a", "v", "e", None)
