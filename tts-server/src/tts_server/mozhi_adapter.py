"""The only file that touches Mozhi. Packages are imported lazily.

Assumed interfaces (spec section 7): `from mozhi_tts import MozhiONNX`,
`MozhiONNX.from_pretrained(dir)(text, voice=, emotion=) -> (audio, sr)`; torch backend runs the
`mozhi-tts "<text>" -o out.wav --voice V --emotion E [--style S]` CLI.
"""

import importlib
import io
import os
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Any

import numpy as np

from tts_server.config import Settings

CLI_NAME = "mozhi-tts"
ONNX_MODULE = "mozhi_tts"
CLI_TIMEOUT_SEC = 300


class MozhiLoadError(RuntimeError):
    pass


class MozhiEngine:
    def __init__(self, settings: Settings):
        self._settings = settings
        self._tts: Any = None
        self._cli: str | None = None

    def load(self) -> None:
        if self._settings.hf_token:
            os.environ.setdefault("HF_TOKEN", self._settings.hf_token)
        if self._settings.mozhi_backend == "onnx":
            self._load_onnx()
        else:
            self._load_torch()

    def _load_onnx(self) -> None:
        try:
            module = importlib.import_module(ONNX_MODULE)
            self._tts = module.MozhiONNX.from_pretrained(self._settings.mozhi_model_dir)
        except Exception as exc:  # missing package, model files or auth
            raise MozhiLoadError(f"cannot load Mozhi ONNX: {exc}") from exc

    def _load_torch(self) -> None:
        self._cli = shutil.which(CLI_NAME)
        if self._cli is None:
            raise MozhiLoadError(f"'{CLI_NAME}' CLI not found")

    def synthesize(
        self, text: str, voice: str, emotion: str, style: str | None
    ) -> tuple[np.ndarray, int]:
        if self._tts is not None:
            audio, rate = self._tts(text, voice=voice, emotion=emotion)
            return np.asarray(audio, dtype=np.float32).reshape(-1), int(rate)
        if self._cli is None:
            raise MozhiLoadError("engine not loaded")
        return self._run_cli(text, voice, emotion, style)

    def _run_cli(
        self, text: str, voice: str, emotion: str, style: str | None
    ) -> tuple[np.ndarray, int]:
        assert self._cli is not None
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out.wav"
            cmd = [self._cli, "-o", str(out), "--voice", voice, "--emotion", emotion]
            if style:
                cmd += ["--style", style]
            cmd += ["--", text]  # text last: a leading "-" is never an option
            subprocess.run(cmd, check=True, timeout=CLI_TIMEOUT_SEC, capture_output=True)
            return _read_wav(out.read_bytes())

    def voices(self) -> list[str]:
        return self._settings.voices

    def emotions(self) -> list[str]:
        return self._settings.emotions


def _read_wav(data: bytes) -> tuple[np.ndarray, int]:
    with wave.open(io.BytesIO(data), "rb") as src:
        rate, width, channels = src.getframerate(), src.getsampwidth(), src.getnchannels()
        frames = src.readframes(src.getnframes())
    if width != 2:
        raise MozhiLoadError("unsupported WAV sample width")
    pcm = np.frombuffer(frames, dtype="<i2").astype(np.float32) / 32768.0
    return pcm.reshape(-1, channels).mean(axis=1), rate
