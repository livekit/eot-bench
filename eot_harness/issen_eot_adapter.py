from __future__ import annotations

import importlib.util
import math
from pathlib import Path
from typing import Any

import numpy as np

from .io import decode_audio, iter_transformed_row
from .languages import supports_any_benchmark_language
from .streaming_stt import SAMPLE_RATE, build_event_prediction_rows, resample_audio

DEFAULT_MODEL_ID = "isseninc/issen-eot"
DEFAULT_REVISION = "ec7edd4ec63ca6b5feed00bef7aa7785530a5513"
DEFAULT_MAX_AUDIO_SEC = 15.0
# The same pause schedule and logit adjustment for every language.
PAUSE_CHECKS_S = (0.2, 0.4, 0.6, 0.8, 1.0)
LOGIT_GAIN_PER_SECOND = 1.5


class _IssenEot:
    use_context = True

    def __init__(
        self,
        *,
        model_id: str = DEFAULT_MODEL_ID,
        revision: str | None = DEFAULT_REVISION,
        max_audio_sec: float = DEFAULT_MAX_AUDIO_SEC,
        device: str | None = None,
        cache_dir: str | None = None,
    ) -> None:
        self.model_id = model_id
        self.revision = revision
        self.max_audio_sec = float(max_audio_sec)
        if not math.isfinite(self.max_audio_sec) or self.max_audio_sec <= 0:
            raise ValueError("ISSEN-EOT max_audio_sec must be finite and positive.")
        base_id = f"{model_id}-{revision}" if revision else model_id
        self.adapter_id = f"{base_id}-isolated" if self.use_context else f"{base_id}-isolated-audio-only"
        self.predictor = _load_issen_eot_predictor(
            model_id=model_id,
            revision=revision,
            device=device,
            cache_dir=cache_dir,
        )

    def supports_language(self, lang_code: str) -> bool:
        return supports_any_benchmark_language(lang_code)

    def _logit(self, audio: dict, messages: list[dict], silence_s: float | None) -> float:
        wav = _mono_16k(audio, max_audio_sec=self.max_audio_sec)
        prompt, history = _extract_context(messages) if self.use_context else ("", [])
        # Qwen ASR 0.0.6 calls the audio tower separately for each clip. The
        # pinned predictor retains only the last hook output, so isolate calls.
        logits = self.predictor.predict_batch_logits(
            wavs=[wav],
            srs=[SAMPLE_RATE],
            assistant_prompts=[prompt],
            histories=[history],
            turn_durs_s=[round(len(audio["array"]) / int(audio["sampling_rate"]), 1)],
            silences_s=[silence_s],
            meta_tags=[""],
            partial_transcripts=[""],
        )
        return float(logits[0])


class IssenEotAdapter(_IssenEot):
    """Unadjusted probabilities for the standard causal prefix interface."""

    display_name = "ISSEN-EOT"

    def predict_batch(self, batch: list[dict]) -> list[float]:
        # The prefix interface does not supply a silence clock.
        return [_sigmoid(self._logit(item["audio"], item.get("messages") or [], None)) for item in batch]


class IssenEotAudioOnlyAdapter(IssenEotAdapter):
    display_name = "ISSEN-EOT (audio-only)"
    use_context = False


class IssenEotStreamingAdapter(_IssenEot):
    """ISSEN-EOT with a fixed elapsed-silence adjustment on the harness pause clock."""

    display_name = "ISSEN-EOT (streaming)"
    concurrency = 1

    def predict_turn(self, row: dict, *, inference_interval: float) -> dict:
        samples, sr = decode_audio(row["audio"])
        # The harness slices each causal prefix. Only completed 200 ms ticks
        # trigger inference, never a partial tick at the end of a span.
        turn = {**row, "audio": {"array": samples, "sampling_rate": sr}, "words": []}
        events = []
        for point in iter_transformed_row(turn, inference_interval=PAUSE_CHECKS_S[0]):
            silence_s = point["silence_dur"]
            if silence_s not in PAUSE_CHECKS_S:
                continue
            logit = self._logit(point["audio"], point["messages"], silence_s)
            offset = LOGIT_GAIN_PER_SECOND * (silence_s - PAUSE_CHECKS_S[0])
            events.append({"timestamp": point["timestamp"], "p_eot": _sigmoid(logit + offset)})

        # Hold each update until the next one, resetting to zero at each pause.
        return {
            "id": row["id"],
            "audio_sec": len(samples) / sr,
            "events": events,
            "prediction_rows": build_event_prediction_rows(row, events, inference_interval=inference_interval),
        }


def _extract_context(messages: list[dict]) -> tuple[str, list[dict[str, str]]]:
    """Exclude all current-turn words and keep the four preceding exchanges."""
    history: list[dict[str, str]] = []
    prompt = ""
    user = ""
    for message in messages:
        content = str(message.get("content") or "").strip()
        if not content:
            continue
        role = str(message.get("role", "")).strip()
        if role == "assistant":
            if prompt or user:
                history.append({"assistant": prompt, "user": user})
            prompt, user = content, ""
        elif role == "user":
            user = f"{user} {content}".strip()
    return prompt, history[-4:]


def _mono_16k(audio: dict[str, Any], *, max_audio_sec: float) -> np.ndarray:
    sample_rate = int(audio["sampling_rate"])
    if sample_rate <= 0:
        raise ValueError("ISSEN-EOT audio sampling_rate must be positive.")
    arr = np.asarray(audio["array"], dtype=np.float32)
    max_input_samples = math.ceil(max_audio_sec * sample_rate)
    if len(arr) > max_input_samples:
        arr = arr[-max_input_samples:]
    wav = resample_audio(arr, sample_rate, SAMPLE_RATE)
    max_output_samples = round(max_audio_sec * SAMPLE_RATE)
    if len(wav) > max_output_samples:
        wav = wav[-max_output_samples:]
    return wav


def _sigmoid(logit: float) -> float:
    return float(1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, logit)))))


def _load_issen_eot_predictor(
    *,
    model_id: str,
    revision: str | None,
    device: str | None,
    cache_dir: str | None,
) -> Any:
    import torch

    local_path = Path(model_id)
    if local_path.exists():
        repo_dir = local_path
    else:
        from huggingface_hub import snapshot_download

        repo_dir = Path(
            snapshot_download(
                repo_id=model_id,
                revision=revision,
                cache_dir=cache_dir,
            ),
        )

    module_path = repo_dir / "issen_eot.py"
    if not module_path.is_file():
        raise FileNotFoundError(f"Expected issen_eot.py in ISSEN-EOT checkpoint directory: {repo_dir}")

    spec = importlib.util.spec_from_file_location("issen_eot", module_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load issen_eot module from {module_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    resolved_device = device or ("cuda:0" if torch.cuda.is_available() else "cpu")
    # Keep compile_layers=False: per-layer torch.compile in PyTorch 2.6 corrupts
    # register_forward_hook mid-layer acoustic taps and shifts finished-turn logits down.
    return module.IssenEotPredictor(
        repo_dir,
        device=resolved_device,
        compile_layers=False,
        cache_dir=cache_dir,
    )
