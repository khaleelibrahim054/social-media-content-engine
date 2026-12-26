import asyncio
import contextlib
import os
import signal
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ProcessResult:
    returncode: int | None  # None when it was killed for taking too long
    stdout: str
    stderr: str
    timed_out: bool


async def run_in_group(
    args: list[str], cwd: Path, env: dict[str, str] | None, timeout_sec: int
) -> ProcessResult:
    """Runs a command in its own process group; on timeout the whole group is killed (a hung `claude` or
    Chromium never outlives its job). `FileNotFoundError` is left to the caller."""
    proc = await asyncio.create_subprocess_exec(
        *args,
        cwd=cwd,
        env=env,
        stdin=asyncio.subprocess.DEVNULL,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        start_new_session=True,
    )
    try:
        out, err = await asyncio.wait_for(proc.communicate(), timeout_sec)
    except TimeoutError:
        with contextlib.suppress(ProcessLookupError):
            os.killpg(proc.pid, signal.SIGKILL)
        out, err = await proc.communicate()
        return ProcessResult(None, out.decode(errors="replace"), err.decode(errors="replace"), True)
    return ProcessResult(proc.returncode, out.decode(errors="replace"), err.decode(errors="replace"), False)
