from pathlib import Path
from typing import Protocol


class RendererClient(Protocol):
    async def render(self, project_dir: Path, out_path: Path) -> None: ...
