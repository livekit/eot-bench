from __future__ import annotations

import math

import numpy as np
import pytest

from eot_harness import issen_eot_adapter
from eot_harness.issen_eot_adapter import (
    DEFAULT_ISSEN_EOT_MODEL_ID,
    DEFAULT_ISSEN_EOT_REVISION,
    IssenEotAdapter,
)


class _FakeIssenEotPredictor:
    def __init__(self) -> None:
        self.calls: list[dict] = []

    def predict_batch_logits(
        self,
        wavs,
        srs,
        assistant_prompts,
        histories,
        turn_durs_s,
        silences_s,
        meta_tags,
        partial_transcripts,
    ):
        self.calls.append(
            {
                "wavs": wavs,
                "srs": srs,
                "assistant_prompts": assistant_prompts,
                "histories": histories,
                "turn_durs_s": turn_durs_s,
                "silences_s": silences_s,
                "meta_tags": meta_tags,
                "partial_transcripts": partial_transcripts,
            }
        )
        return np.array([float(len(w) / 16000.0 - 1.0) for w in wavs], dtype=np.float64)


@pytest.fixture
def fake_predictor(monkeypatch):
    fake = _FakeIssenEotPredictor()
    monkeypatch.setattr(issen_eot_adapter, "_load_issen_eot", lambda **_: fake)
    return fake


def _item(n: int, messages=None, channels: int = 1, sample_rate: int = 16_000):
    array = np.ones((n, channels), dtype=np.float32) if channels > 1 else np.ones(n, dtype=np.float32)
    return {"audio": {"array": array, "sampling_rate": sample_rate}, "messages": messages or []}


def test_issen_eot_extracts_prior_context_and_never_leaks_current_turn_words(fake_predictor) -> None:
    adapter = IssenEotAdapter()
    assert adapter.display_name == "ISSEN-EOT"
    assert adapter.adapter_id == f"{DEFAULT_ISSEN_EOT_MODEL_ID}-{DEFAULT_ISSEN_EOT_REVISION}"
    assert adapter.max_audio_sec == 15.0
    assert getattr(adapter, "score_point", None) is None

    messages = [
        {"role": "assistant", "content": "First question"},
        {"role": "user", "content": "an earlier answer"},
        {"role": "assistant", "content": "What is your phone number?"},
        # Current-turn words appended by the harness: the model must not get them.
        {"role": "user", "content": "five five five"},
    ]
    scores = adapter.predict_batch([_item(16_000, messages), _item(32_000), _item(16_000, channels=2)])

    expected = [
        1.0 / (1.0 + math.exp(-0.0)),
        1.0 / (1.0 + math.exp(-1.0)),
        1.0 / (1.0 + math.exp(-0.0)),
    ]
    assert scores == pytest.approx(expected)
    assert len(fake_predictor.calls) == 1
    call = fake_predictor.calls[0]
    assert call["assistant_prompts"] == ["What is your phone number?", "", ""]
    assert call["histories"] == [[{"assistant": "First question", "user": "an earlier answer"}], [], []]
    assert call["partial_transcripts"] == ["", "", ""]
    assert call["silences_s"] == [None, None, None]
    assert call["turn_durs_s"] == [1.0, 2.0, 1.0]
    assert call["srs"] == [16_000, 16_000, 16_000]
    assert [w.ndim for w in call["wavs"]] == [1, 1, 1]
    assert all(w.dtype == np.float32 for w in call["wavs"])
    assert adapter.predict_batch([]) == []


def test_issen_eot_supports_all_benchmark_languages(fake_predictor) -> None:
    adapter = IssenEotAdapter()
    for lang in ("en", "EN", "es", "de", "fr", "ja", "zh", "ar", "hi", "id", "it", "ko", "nl", "pt", "tr"):
        assert adapter.supports_language(lang)
    assert not adapter.supports_language("xx")


def test_issen_eot_resamples_and_caps_audio_window(fake_predictor) -> None:
    adapter = IssenEotAdapter(max_audio_sec=2.0)
    adapter.predict_batch([_item(8_000, sample_rate=8_000), _item(48_000, sample_rate=16_000)])

    call = fake_predictor.calls[0]
    assert [w.shape for w in call["wavs"]] == [(16_000,), (32_000,)]
    assert call["turn_durs_s"] == [1.0, 2.0]


def test_issen_eot_sub_batches_large_batches(fake_predictor) -> None:
    adapter = IssenEotAdapter(sub_batch_size=2)
    scores = adapter.predict_batch([_item(16_000) for _ in range(5)])

    assert len(scores) == 5
    assert [len(call["wavs"]) for call in fake_predictor.calls] == [2, 2, 1]


def test_issen_eot_loader_passes_pinned_model_id_and_revision(monkeypatch) -> None:
    seen = []
    monkeypatch.setattr(issen_eot_adapter, "_load_issen_eot", lambda **kwargs: seen.append(kwargs))

    IssenEotAdapter()
    IssenEotAdapter(model_id="/tmp/local-issen-eot", revision=None, device="cpu")

    assert seen == [
        {
            "model_id": DEFAULT_ISSEN_EOT_MODEL_ID,
            "revision": DEFAULT_ISSEN_EOT_REVISION,
            "device": None,
        },
        {
            "model_id": "/tmp/local-issen-eot",
            "revision": None,
            "device": "cpu",
        },
    ]
