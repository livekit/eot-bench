from __future__ import annotations

from typing import Any

import numpy as np

from .io import DEFAULT_INFERENCE_INTERVAL, decode_audio
from .smart_turn_adapter import _load_smart_turn_feature_extractor, _resample_audio
from .streaming_stt import build_event_prediction_rows

DEFAULT_MODEL_ID = "adimyth/indic-smart-turn"
DEFAULT_MODEL_FILENAME = "indic-smart-turn-small-fp32.onnx"
DEFAULT_REVISION = "4f135d433a5b243d2c14cf50380493fe29f5c9b0"
MIN_SILENCE_SEC = 0.2


class IndicSmartTurnAdapter:
    """Score user audio with Indic Smart Turn, an audio-only whisper-small encoder with a pooling classifier.

    A voice agent asks the model once a pause has lasted 0.2 s and again every
    0.1 s while the silence continues, and the adapter does the same. A pause
    therefore starts at 0.0 until its first score. Each score uses the last 8 s
    of audio up to its timestamp, no later audio and no text.
    """

    display_name = "Indic Smart Turn"
    # Of these, only English and Hindi are in the training data. The other twelve show how far the model carries over.
    languages = ("ar", "de", "en", "es", "fr", "hi", "id", "it", "ja", "ko", "nl", "pt", "tr", "zh")
    concurrency = 1

    def __init__(self, *, model_id: str = DEFAULT_MODEL_ID, revision: str | None = DEFAULT_REVISION, model_filename: str = DEFAULT_MODEL_FILENAME, sample_rate: int = 16000, chunk_length_sec: float = 8.0) -> None:
        self.model_id = model_id
        self.revision = revision
        self.sample_rate = int(sample_rate)
        self.max_samples = int(chunk_length_sec * sample_rate)
        self.adapter_id = f"{model_id}-{model_filename.replace('.onnx', '')}" + (f"-{revision}" if revision else "")
        self.session = _load_session(model_id=model_id, model_filename=model_filename, revision=revision)
        self.feature_extractor = _load_smart_turn_feature_extractor(chunk_length=chunk_length_sec)

    def supports_language(self, lang_code: str) -> bool:
        return lang_code.lower().split("-")[0] in self.languages

    def predict_turn(self, row: dict[str, Any], *, inference_interval: float = DEFAULT_INFERENCE_INTERVAL) -> dict[str, Any]:
        samples, sample_rate = decode_audio(row["audio"])
        samples = np.asarray(samples, dtype=np.float32)
        if sample_rate != self.sample_rate:
            samples = _resample_audio(samples, orig_freq=sample_rate, new_freq=self.sample_rate)
        events = [{"timestamp": time, "p_eot": self._score(samples[: int(round(time * self.sample_rate))])} for time in _ask_times(row["silence_spans"], inference_interval)]
        return {"id": row["id"], "audio_sec": float(len(samples) / self.sample_rate), "events": events, "prediction_rows": build_event_prediction_rows(row, events, inference_interval=inference_interval)}

    def _score(self, heard: np.ndarray) -> float:
        heard = heard[-self.max_samples :]
        heard = np.pad(heard, (self.max_samples - len(heard), 0))
        features = self.feature_extractor(heard, sampling_rate=self.sample_rate, return_tensors="np", padding="max_length", max_length=self.max_samples, truncation=True, do_normalize=True).input_features
        return float(self.session.run(None, {"input_features": features.astype(np.float32)})[0].reshape(-1)[0])


def _ask_times(silence_spans, interval: float) -> list[float]:
    """Every `interval` from 0.2 s into each pause until the pause ends."""
    times = []
    for span in silence_spans:
        steps = int((float(span["end"]) - float(span["start"]) - MIN_SILENCE_SEC) / interval + 1e-6)
        if float(span["end"]) - float(span["start"]) >= MIN_SILENCE_SEC - 1e-9:
            times += [round(float(span["start"]) + MIN_SILENCE_SEC + step * interval, 6) for step in range(steps + 1)]
    return times


def _load_session(*, model_id: str, model_filename: str, revision: str | None):
    import onnxruntime as ort
    from huggingface_hub import hf_hub_download

    path = model_id if model_id.endswith(".onnx") else hf_hub_download(model_id, model_filename, revision=revision)
    return ort.InferenceSession(path, providers=["CPUExecutionProvider"])
