from __future__ import annotations

import numpy as np
import pytest

from eot_harness import vad_start as module

WINDOW = 512


class FakeVAD:
    """Report speech for the windows whose first sample is non-zero."""

    def __init__(self) -> None:
        self.resets = 0

    def reset(self) -> None:
        self.resets += 1

    def predict(self, window: np.ndarray) -> float:
        assert window.dtype == np.int16
        assert len(window) == WINDOW
        return 0.9 if window[0] else 0.1


@pytest.fixture
def fake_vad(monkeypatch) -> FakeVAD:
    vad = FakeVAD()
    monkeypatch.setattr(module, "_vad", lambda: (vad, WINDOW))
    return vad


def _pcm(total_windows: int, speech_windows: list[int]) -> np.ndarray:
    pcm = np.zeros(total_windows * WINDOW, dtype=np.int16)
    for index in speech_windows:
        pcm[index * WINDOW : (index + 1) * WINDOW] = 1000
    return pcm


def test_vad_clip_start_sample_is_half_a_second_before_the_vad_start(fake_vad) -> None:
    # Speech starts at window 40: sample 20480. clip_start = 20480 - 8000.
    pcm = _pcm(60, list(range(40, 60)))

    assert module.vad_clip_start_sample(pcm) == 12480
    assert fake_vad.resets == 1


def test_vad_clip_start_sample_is_zero_when_speech_starts_in_the_first_half_second(fake_vad) -> None:
    # Speech starts at window 10: sample 5120, less than 8000.
    assert module.vad_clip_start_sample(_pcm(30, list(range(10, 30)))) == 0


def test_vad_clip_start_sample_ignores_speech_shorter_than_min_speech_duration(fake_vad) -> None:
    # One 32 ms window is shorter than the 50 ms minimum, so speech starts at window 40.
    pcm = _pcm(60, [20, *range(40, 60)])

    assert module.vad_clip_start_sample(pcm) == 40 * WINDOW - 8000


def test_vad_clip_start_sample_is_zero_without_speech(fake_vad) -> None:
    assert module.vad_clip_start_sample(_pcm(60, [])) == 0
    assert module.vad_clip_start_sample(np.zeros(100, dtype=np.int16)) == 0


def test_vad_clip_start_converts_float_audio_and_returns_seconds(fake_vad) -> None:
    array = _pcm(60, list(range(40, 60))).astype(np.float32) / 32767.0

    assert module.vad_clip_start(array, 16000) == 12480 / 16000


def test_vad_clip_start_sample_runs_the_real_vad_on_silence() -> None:
    pytest.importorskip("livekit.local_inference")

    assert module.vad_clip_start_sample(np.zeros(16000, dtype=np.int16)) == 0
