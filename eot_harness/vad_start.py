"""Find where a turn starts, as the LiveKit Agents SDK does.

The SDK starts a turn at the VAD start of speech and keeps 0.5 s of audio before
it (`prefix_padding_duration`). The turn detector models read the turn from that
point, and `turn_samples` counts from it. This module finds the same point with
the VAD of `livekit-local-inference` and the SDK default VAD options.
"""

from __future__ import annotations

import math
import threading

import numpy as np

from .streaming_stt import resample_audio

VAD_SAMPLE_RATE = 16000
# SDK defaults of `livekit.agents.inference.VAD`.
VAD_ACTIVATION_THRESHOLD = 0.5
VAD_MIN_SPEECH_DURATION = 0.05
VAD_PREFIX_PADDING_DURATION = 0.5
_EPS = 1e-6

_thread_local = threading.local()


def vad_clip_start_sample(pcm16: np.ndarray) -> int:
    """Return the first sample of the turn in 16 kHz mono PCM16 audio.

    That is `max(0, vad_start - 0.5 s)`, where `vad_start` is the first VAD start
    of speech. Without speech the turn starts at sample 0.
    """
    vad_start = _vad_start_sample(pcm16)
    if vad_start is None:
        return 0
    return max(0, vad_start - int(VAD_PREFIX_PADDING_DURATION * VAD_SAMPLE_RATE))


def vad_clip_start(array: np.ndarray, sample_rate: int) -> float:
    """Return the turn start in seconds for mono float audio at any sample rate."""
    array = np.asarray(array, dtype=np.float32)
    if sample_rate != VAD_SAMPLE_RATE:
        array = resample_audio(array, sample_rate, VAD_SAMPLE_RATE)
    pcm16 = (np.clip(array, -1.0, 1.0) * 32767.0).astype(np.int16)
    return vad_clip_start_sample(pcm16) / VAD_SAMPLE_RATE


def _vad_start_sample(pcm16: np.ndarray) -> int | None:
    """Return the first sample of the speech run that makes the SDK VAD start speech."""
    vad, window = _vad()
    vad.reset()
    pcm16 = np.ascontiguousarray(pcm16, dtype=np.int16)
    min_windows = math.ceil(VAD_MIN_SPEECH_DURATION * VAD_SAMPLE_RATE / window - _EPS)
    speech_windows = 0
    for offset in range(0, len(pcm16) - window + 1, window):
        if vad.predict(pcm16[offset : offset + window]) >= VAD_ACTIVATION_THRESHOLD:
            speech_windows += 1
            if speech_windows >= min_windows:
                return offset - (speech_windows - 1) * window
        else:
            speech_windows = 0
    return None


def _vad():
    """Return this thread's VAD and its window size; the VAD keeps state between calls."""
    vad = getattr(_thread_local, "vad", None)
    if vad is None:
        try:
            from livekit.local_inference import VAD, VAD_WINDOW_SAMPLES
        except ImportError as exc:
            raise RuntimeError(
                "Finding the VAD start of a turn requires `livekit-local-inference`."
            ) from exc
        vad = _thread_local.vad = (VAD(), int(VAD_WINDOW_SAMPLES))
    return vad
