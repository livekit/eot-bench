from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest

from eot_harness import issen_eot_adapter
from eot_harness.issen_eot_adapter import (
    IssenEotAdapter,
    IssenEotAudioOnlyAdapter,
    IssenEotStreamingAdapter,
)
from eot_harness.languages import BENCHMARK_LANGUAGES


class _FakePredictor:
    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    def predict_batch_logits(
        self,
        *,
        wavs: list[np.ndarray],
        srs: list[int],
        assistant_prompts: list[str],
        histories: list[list[dict[str, str]]],
        turn_durs_s: list[float | None],
        silences_s: list[float | None],
        meta_tags: list[str],
        partial_transcripts: list[str],
    ) -> np.ndarray:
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
            },
        )
        return np.array([float(len(w)) / 1600.0 - 1.0 for w in wavs], dtype=np.float64)


@pytest.fixture
def fake_predictor(monkeypatch: pytest.MonkeyPatch) -> _FakePredictor:
    fake = _FakePredictor()
    monkeypatch.setattr(issen_eot_adapter, "_load_issen_eot_predictor", lambda **_: fake)
    return fake


def _item(
    n: int,
    messages: list[dict[str, Any]] | None = None,
    *,
    channels: int = 1,
    sample_rate: int = 16_000,
) -> dict[str, Any]:
    array = np.ones((n, channels), dtype=np.float32) if channels > 1 else np.ones(n, dtype=np.float32)
    return {"audio": {"array": array, "sampling_rate": sample_rate}, "messages": messages or []}


def test_adapter_reads_prior_exchanges_and_isolates_each_prefix(
    fake_predictor: _FakePredictor,
) -> None:
    adapter = IssenEotAdapter()
    assert adapter.display_name == "ISSEN-EOT"
    assert adapter.adapter_id == f"isseninc/issen-eot-{issen_eot_adapter.DEFAULT_REVISION}-isolated"
    assert adapter.max_audio_sec == 15.0
    assert getattr(adapter, "score_point", None) is None

    messages = [
        {"role": "assistant", "content": "First question"},
        {"role": "user", "content": "earlier answer"},
        {"role": "assistant", "content": "What is your phone number?"},
        # Current-turn words appended by the harness must never be passed.
        {"role": "user", "content": "five five five"},
    ]
    scores = adapter.predict_batch(
        [
            _item(1600, messages),
            _item(3200, [{"role": "assistant", "content": None}]),
            _item(4800, channels=2),
        ],
    )

    expected = [1.0 / (1.0 + math.exp(-z)) for z in (0.0, 1.0, 2.0)]
    assert scores == pytest.approx(expected)
    calls = fake_predictor.calls
    assert len(calls) == 3
    assert [c["assistant_prompts"] for c in calls] == [["What is your phone number?"], [""], [""]]
    assert calls[0]["histories"] == [[{"assistant": "First question", "user": "earlier answer"}]]
    assert [c["turn_durs_s"] for c in calls] == [[0.1], [0.2], [0.3]]
    for call in calls:
        assert call["partial_transcripts"] == [""]
        assert call["srs"] == [16_000]
        assert call["silences_s"] == [None]
        assert len(call["wavs"]) == 1
        assert call["wavs"][0].ndim == 1
        assert call["wavs"][0].dtype == np.float32
    assert adapter.predict_batch([]) == []


def test_audio_only_variant_ignores_messages_and_has_distinct_adapter_id(
    fake_predictor: _FakePredictor,
) -> None:
    adapter = IssenEotAudioOnlyAdapter(revision="abc123")
    assert adapter.display_name == "ISSEN-EOT (audio-only)"
    assert adapter.adapter_id == "isseninc/issen-eot-abc123-isolated-audio-only"
    assert adapter.use_context is False
    assert getattr(adapter, "score_point", None) is None

    adapter.predict_batch([_item(1600, [{"role": "assistant", "content": "ignored"}])])
    assert fake_predictor.calls[0]["assistant_prompts"] == [""]


def test_resamples_non_16k_and_trims_to_max_audio_sec(fake_predictor: _FakePredictor) -> None:
    adapter = IssenEotAdapter(max_audio_sec=1.0)
    adapter.predict_batch([_item(16_000, sample_rate=8_000)])

    wav = fake_predictor.calls[0]["wavs"][0]
    assert wav.shape == (16_000,)
    assert wav.dtype == np.float32


def test_rejects_invalid_sample_rate(fake_predictor: _FakePredictor) -> None:
    adapter = IssenEotAdapter()
    with pytest.raises(ValueError, match="sampling_rate must be positive"):
        adapter.predict_batch([_item(160, sample_rate=0)])


@pytest.mark.parametrize("max_audio_sec", [0.0, -1.0, float("nan"), float("inf")])
def test_rejects_invalid_max_audio_sec_before_loading(max_audio_sec: float) -> None:
    with pytest.raises(ValueError, match="max_audio_sec"):
        IssenEotAdapter(max_audio_sec=max_audio_sec)


def test_supports_all_benchmark_languages(fake_predictor: _FakePredictor) -> None:
    adapter = IssenEotAdapter()
    for lang in BENCHMARK_LANGUAGES:
        assert adapter.supports_language(lang)
    assert adapter.supports_language(" EN ")
    assert not adapter.supports_language("xx")


def test_loader_uses_pinned_revision_and_compile_layers_false(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_dir = tmp_path / "issen-eot"
    repo_dir.mkdir()
    (repo_dir / "issen_eot.py").write_text(
        "class IssenEotPredictor:\n"
        "    def __init__(self, ckpt_dir, *, device, compile_layers, cache_dir=None, mono_only=False):\n"
        "        self.ckpt_dir = ckpt_dir\n"
        "        self.device = device\n"
        "        self.compile_layers = compile_layers\n"
        "        self.cache_dir = cache_dir\n"
        "        self.mono_only = mono_only\n",
        encoding="utf-8",
    )

    download_calls: list[dict[str, Any]] = []

    def fake_snapshot_download(**kwargs: Any) -> str:
        download_calls.append(kwargs)
        return str(repo_dir)

    monkeypatch.setattr("huggingface_hub.snapshot_download", fake_snapshot_download)
    monkeypatch.setitem(
        sys.modules,
        "torch",
        SimpleNamespace(cuda=SimpleNamespace(is_available=lambda: False)),
    )

    adapter = IssenEotAdapter()
    assert download_calls == [
        {
            "repo_id": issen_eot_adapter.DEFAULT_MODEL_ID,
            "revision": issen_eot_adapter.DEFAULT_REVISION,
            "cache_dir": None,
        },
    ]
    assert adapter.predictor.ckpt_dir == repo_dir
    assert adapter.predictor.device == "cpu"
    assert adapter.predictor.compile_layers is False
    assert adapter.predictor.mono_only is True


def test_loader_accepts_local_directory_without_download(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    (tmp_path / "issen_eot.py").write_text(
        "class IssenEotPredictor:\n"
        "    def __init__(self, ckpt_dir, *, device, compile_layers, cache_dir=None, mono_only=False):\n"
        "        self.ckpt_dir = ckpt_dir\n"
        "        self.device = device\n"
        "        self.compile_layers = compile_layers\n",
        encoding="utf-8",
    )

    def fail_download(**_: Any) -> str:
        raise AssertionError("snapshot_download should not be called for local checkpoints")

    monkeypatch.setattr("huggingface_hub.snapshot_download", fail_download)
    monkeypatch.setitem(
        sys.modules,
        "torch",
        SimpleNamespace(cuda=SimpleNamespace(is_available=lambda: False)),
    )

    adapter = IssenEotAdapter(model_id=str(tmp_path), revision=None, device="cpu")
    assert adapter.predictor.ckpt_dir == tmp_path
    assert adapter.predictor.compile_layers is False


def test_cli_predict_smoke_writes_causal_predictions_and_manifest(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    fake_predictor: _FakePredictor,
) -> None:
    import pandas as pd
    from datasets import Dataset

    from eot_harness.cli import _run_predict, build_parser

    row = {
        "id": "issen-turn-1",
        "language": "en",
        "audio": {"array": np.linspace(0.0, 1.0, 16_000).tolist(), "sampling_rate": 16_000},
        "messages": [{"role": "assistant", "content": "Which day works best?"}],
        "words": [{"word": "Tuesday", "start": 0.0, "end": 0.05}],
        "silence_spans": [{"start": 0.1, "end": 0.2}, {"start": 0.3, "end": 0.5}],
    }
    monkeypatch.setattr("eot_harness.cli.load_hf_dataset", lambda *args, **kwargs: Dataset.from_list([row]))
    args = build_parser().parse_args(
        [
            "predict",
            "--path",
            "test/issen",
            "--name",
            "en",
            "--split",
            "validation",
            "--adapter",
            "eot_harness.issen_eot_adapter:IssenEotAdapter",
            "--batch-size",
            "4",
            "--output-dir",
            str(tmp_path),
        ],
    )

    run_dir = _run_predict(args)[0]
    predictions = pd.read_parquet(run_dir / "predictions.parquet")
    assert predictions["label"].tolist() == ["hold", "hold", "eot", "eot", "eot"]
    assert predictions["timestamp"].tolist() == pytest.approx([0.1, 0.2, 0.3, 0.4, 0.5])
    assert all(0.0 < p < 1.0 for p in predictions["p_eot"].tolist())
    assert all(
        prompt == "Which day works best?"
        for call in fake_predictor.calls
        for prompt in call["assistant_prompts"]
    )
    assert all(
        pt == ""
        for call in fake_predictor.calls
        for pt in call["partial_transcripts"]
    )

    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["display_name"] == "ISSEN-EOT"
    assert manifest["model"]["max_audio_sec"] == 15.0
    assert "score_point" not in manifest


def test_streaming_uses_elapsed_silence_and_resets_between_pauses(fake_predictor):
    adapter = IssenEotStreamingAdapter()
    row = {
        **_item(48_000, [{"role": "assistant", "content": "Last question"}]),
        "id": "sample",
        "language": "en",
        "words": [{"word": "hidden", "end": 0.1}],
        "silence_spans": [
            {"start": 0.1, "end": 0.299, "label": "hold"},
            {"start": 0.4, "end": 1.8, "label": "hold"},
            {"start": 2.0, "end": 2.4, "label": "hold"},
        ],
    }
    result = adapter.predict_turn(row, inference_interval=0.1)
    calls = fake_predictor.calls
    assert [c["silences_s"][0] for c in calls] == [0.2, 0.4, 0.6, 0.8, 1.0, 0.2, 0.4]
    assert [c["turn_durs_s"][0] for c in calls] == [0.6, 0.8, 1.0, 1.2, 1.4, 2.2, 2.4]
    assert all(c["assistant_prompts"] == ["Last question"] and c["partial_transcripts"] == [""] for c in calls)
    assert [event["timestamp"] for event in result["events"]] == [0.6, 0.8, 1.0, 1.2, 1.4, 2.2, 2.4]
    scores = {point["timestamp"]: point["p_eot"] for point in result["prediction_rows"]}
    assert scores[0.299] == scores[0.5] == scores[2.1] == 0.0
    assert scores[0.6] == scores[0.7] == pytest.approx(1 / (1 + math.exp(-5)))
    assert scores[0.8] == pytest.approx(1 / (1 + math.exp(-7.3)))
    assert scores[1.4] == scores[1.8]
    # An explicitly annotated hold can be the final span in v1.1.
    assert result["prediction_rows"][-1]["label"] == "hold"


def test_streaming_score_does_not_depend_on_future_audio_or_annotations(fake_predictor):
    adapter = IssenEotStreamingAdapter(max_audio_sec=1)
    row = {
        **_item(48_000),
        "id": "prefix",
        "language": "en",
        "silence_spans": [{"start": 1.0, "end": 1.25, "label": "hold"}],
    }
    first = adapter.predict_turn(row, inference_interval=0.1)
    row["audio"]["array"][19_200:] = -1
    row["silence_spans"] = [{"start": 1.0, "end": 2.0, "label": "eot"}]
    row["words"] = [{"word": "future", "end": 1.9}]
    second = adapter.predict_turn(row, inference_interval=0.1)
    assert first["events"] == second["events"][:1]
    assert fake_predictor.calls[1]["turn_durs_s"] == [1.2]
    assert fake_predictor.calls[1]["wavs"][0].shape == (16_000,)
    np.testing.assert_array_equal(fake_predictor.calls[1]["wavs"][0], np.ones(16_000))
    assert fake_predictor.calls[1]["partial_transcripts"] == [""]


def test_streaming_cli_writes_all_spans_and_accepts_default_reporting_grid(tmp_path, monkeypatch, fake_predictor):
    import pandas as pd

    from eot_harness.cli import _run_predict_streaming, build_parser
    from eot_harness.modal_runner import (
        _read_prediction_payload,
        _write_prediction_payload,
    )

    row = {
        **_item(16_000),
        "id": "short",
        "language": "en",
        "silence_spans": [{"start": 0.1, "end": 0.2}, {"start": 0.3, "end": 0.5, "label": "hold"}],
    }
    monkeypatch.setattr("eot_harness.cli.load_hf_dataset", lambda *args, **kwargs: [row])
    args = build_parser().parse_args([
        "predict-streaming", "--path", "test/issen", "--name", "all",
        "--adapter", "eot_harness.issen_eot_adapter:IssenEotStreamingAdapter",
        "--output-dir", str(tmp_path),
    ])
    run_dir = _run_predict_streaming(args)[0]
    predictions = pd.read_parquet(run_dir / "predictions.parquet")
    assert predictions["label"].tolist() == ["hold"] * 5
    assert predictions["timestamp"].tolist() == pytest.approx([0.1, 0.2, 0.3, 0.4, 0.5])
    assert predictions["p_eot"].tolist()[:4] == [0.0] * 4
    assert predictions["p_eot"].iloc[-1] > 0
    manifest = json.loads((run_dir / "manifest.json").read_text())
    assert manifest["streaming"] and "score_point" not in manifest
    payload = _read_prediction_payload(tmp_path, run_dir)
    restored = _write_prediction_payload(payload, tmp_path / "restored")[0]
    for filename in ("predictions.parquet", "manifest.json", "events.parquet", "summary.json"):
        assert (run_dir / filename).read_bytes() == (restored / filename).read_bytes()
