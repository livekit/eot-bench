from __future__ import annotations

import numpy as np
import pytest

from eot_harness import indic_smart_turn_adapter as mod

RATE = 16000


class _Extractor:
    def __init__(self):
        self.seen = []

    def __call__(self, samples, **kwargs):
        self.seen.append(np.asarray(samples))
        return type("Features", (), {"input_features": np.asarray([[[samples.max()]]], dtype=np.float32)})()


class _Session:
    def run(self, _, inputs):
        return [inputs["input_features"][:, 0, -1:]]


@pytest.fixture
def adapter(monkeypatch):
    extractor = _Extractor()
    monkeypatch.setattr(mod, "_load_session", lambda **_: _Session())
    monkeypatch.setattr(mod, "_load_smart_turn_feature_extractor", lambda **_: extractor)
    adapter = mod.IndicSmartTurnAdapter(revision="abc")
    adapter.extractor = extractor
    return adapter


def _row(spans, seconds=12.0):
    ramp = np.arange(int(seconds * RATE), dtype=np.float32) / RATE  # each sample holds its own time, so the largest one shows how far the model heard
    return {"id": "t", "language": "hi", "audio": {"array": ramp, "sampling_rate": RATE}, "silence_spans": [{"start": a, "end": b} for a, b in spans]}


def test_first_score_after_200_ms_then_every_interval(adapter):
    rows = adapter.predict_turn(_row([(2.0, 2.5)]))["prediction_rows"]
    assert [row["silence_dur"] for row in rows] == pytest.approx([0.0, 0.1, 0.2, 0.3, 0.4, 0.5])
    assert [row["p_eot"] for row in rows] == pytest.approx([0.0, 0.0, 2.2, 2.3, 2.4, 2.5], abs=1e-3)


def test_each_score_hears_nothing_after_its_timestamp(adapter):
    for row in adapter.predict_turn(_row([(1.0, 1.4), (9.0, 10.0)]))["prediction_rows"]:
        assert row["p_eot"] <= row["timestamp"]


def test_a_new_pause_starts_at_zero_and_short_pauses_are_never_asked(adapter):
    rows = adapter.predict_turn(_row([(1.0, 1.3), (3.0, 3.15), (5.0, 5.2)]))["prediction_rows"]
    assert all(row["p_eot"] == 0.0 for row in rows if row["silence_dur"] < 0.19)
    assert len(adapter.extractor.seen) == 3


def test_window_is_always_eight_seconds(adapter):
    adapter.predict_turn(_row([(1.0, 1.2), (11.0, 11.2)]))
    assert [len(samples) for samples in adapter.extractor.seen] == [8 * RATE, 8 * RATE]


def test_identity_languages_and_repeated_scoring(adapter):
    assert adapter.adapter_id.endswith("-abc") and adapter.display_name == "Indic Smart Turn"
    assert len(adapter.languages) == 14 and all(adapter.supports_language(lang) for lang in ("en", "hi", "fr-FR", "zh")) and not adapter.supports_language("sv")
    assert getattr(adapter, "score_point", None) is None
