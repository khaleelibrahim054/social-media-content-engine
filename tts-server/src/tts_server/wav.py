"""Float samples <-> 16-bit PCM WAV bytes."""

import io
import wave

import numpy as np

PCM_MAX = 32767


def encode_wav(samples: np.ndarray, sample_rate: int) -> bytes:
    mono = np.asarray(samples, dtype=np.float64).reshape(-1)
    pcm = (np.clip(np.nan_to_num(mono), -1.0, 1.0) * PCM_MAX).astype("<i2")
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(sample_rate)
        out.writeframes(pcm.tobytes())
    return buffer.getvalue()


class WavFormatError(ValueError):
    pass


def read_wav(data: bytes) -> tuple[np.ndarray, int]:
    """16-bit PCM WAV bytes -> mono float samples in [-1, 1] and the sample rate."""
    with wave.open(io.BytesIO(data), "rb") as src:
        rate, width, channels = src.getframerate(), src.getsampwidth(), src.getnchannels()
        frames = src.readframes(src.getnframes())
    if width != 2:
        raise WavFormatError("unsupported WAV sample width")
    pcm = np.frombuffer(frames, dtype="<i2").astype(np.float32) / 32768.0
    return pcm.reshape(-1, channels).mean(axis=1), rate
