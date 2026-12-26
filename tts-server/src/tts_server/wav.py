"""Float samples -> 16-bit PCM WAV bytes."""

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
