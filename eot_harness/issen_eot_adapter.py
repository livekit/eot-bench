from __future__ import annotations

import importlib.util
import math
from pathlib import Path

import numpy as np

from .languages import supports_any_benchmark_language
from .streaming_stt import SAMPLE_RATE, resample_audio

DEFAULT_ISSEN_EOT_MODEL_ID = "isseninc/issen-eot"
DEFAULT_ISSEN_EOT_REVISION = "ec7edd4ec63ca6b5feed00bef7aa7785530a5513"
DEFAULT_MAX_AUDIO_SEC = 15.0
DEFAULT_SUB_BATCH_SIZE = 16


class IssenEotAdapter:
    """Score causal user audio with ISSEN-EOT (Qwen3-ASR-1.7B, Apache-2.0).

    ISSEN-EOT hears up to 15 seconds of recent 16 kHz mono user audio and reads
    prior conversation context (up to the preceding assistant message) in a
    single forward pass. It never reads the transcript words of the turn under
    judgement. Metrics sweep the full score trace across silence timestamps.
    """

    display_name = "ISSEN-EOT"

    def __init__(
        self,
        *,
        model_id: str = DEFAULT_ISSEN_EOT_MODEL_ID,
        revision: str | None = DEFAULT_ISSEN_EOT_REVISION,
        max_audio_sec: float = DEFAULT_MAX_AUDIO_SEC,
        sub_batch_size: int = DEFAULT_SUB_BATCH_SIZE,
        device: str | None = None,
    ) -> None:
        if max_audio_sec <= 0:
            raise ValueError("max_audio_sec must be positive")
        if sub_batch_size <= 0:
            raise ValueError("sub_batch_size must be positive")
        self.model_id = model_id
        self.revision = revision
        self.max_audio_sec = float(max_audio_sec)
        self.sub_batch_size = int(sub_batch_size)
        self.max_samples = int(round(self.max_audio_sec * SAMPLE_RATE))
        self.adapter_id = f"{model_id}-{revision}" if revision else model_id
        self.predictor = _load_issen_eot(
            model_id=model_id,
            revision=revision,
            device=device,
        )

    def supports_language(self, lang_code: str) -> bool:
        return supports_any_benchmark_language(lang_code)

    def predict_batch(self, batch: list[dict]) -> list[float]:
        if not batch:
            return []

        probs: list[float] = []
        for start in range(0, len(batch), self.sub_batch_size):
            chunk = batch[start : start + self.sub_batch_size]
            wavs: list[np.ndarray] = []
            srs: list[int] = []
            assistant_prompts: list[str] = []
            histories: list[list[dict[str, str]]] = []
            turn_durs_s: list[float] = []
            silences_s: list[float | None] = []
            meta_tags: list[str] = []
            partial_transcripts: list[str] = []

            for item in chunk:
                wav = _mono_16k(item["audio"], max_samples=self.max_samples)
                assistant_prompt, history = _extract_context(item.get("messages") or [])
                wavs.append(wav)
                srs.append(SAMPLE_RATE)
                assistant_prompts.append(assistant_prompt)
                histories.append(history)
                turn_durs_s.append(round(len(wav) / float(SAMPLE_RATE), 1))
                silences_s.append(None)
                meta_tags.append("")
                partial_transcripts.append("")

            logits = self.predictor.predict_batch_logits(
                wavs,
                srs,
                assistant_prompts,
                histories,
                turn_durs_s,
                silences_s,
                meta_tags,
                partial_transcripts,
            )
            for logit in np.asarray(logits, dtype=np.float64).reshape(-1).tolist():
                probs.append(_sigmoid(float(logit)))

        return probs


def _mono_16k(audio: dict, *, max_samples: int) -> np.ndarray:
    wav = resample_audio(audio["array"], int(audio["sampling_rate"]), SAMPLE_RATE)
    if len(wav) > max_samples:
        wav = wav[-max_samples:]
    return np.asarray(wav, dtype=np.float32)


def _extract_context(messages: list[dict]) -> tuple[str, list[dict[str, str]]]:
    """Return (last_assistant_message, prior_turns) without any current-turn user words."""
    last_assistant_idx: int | None = None
    for idx in range(len(messages) - 1, -1, -1):
        if str(messages[idx].get("role", "")).strip() == "assistant":
            last_assistant_idx = idx
            break

    if last_assistant_idx is None:
        return "", []

    assistant_prompt = str(messages[last_assistant_idx].get("content") or "").strip()
    history: list[dict[str, str]] = []
    pending_assistant = ""
    for msg in messages[:last_assistant_idx]:
        role = str(msg.get("role", "")).strip()
        content = str(msg.get("content") or "").strip()
        if not content:
            continue
        if role == "assistant":
            if pending_assistant:
                history.append({"assistant": pending_assistant, "user": ""})
            pending_assistant = content
        elif role == "user":
            history.append({"assistant": pending_assistant, "user": content})
            pending_assistant = ""
    if pending_assistant:
        history.append({"assistant": pending_assistant, "user": ""})

    return assistant_prompt, history


def _sigmoid(logit: float) -> float:
    clamped = max(-30.0, min(30.0, logit))
    return 1.0 / (1.0 + math.exp(-clamped))


def _load_issen_eot(*, model_id: str, revision: str | None, device: str | None):
    import torch
    from huggingface_hub import snapshot_download

    candidate_dir = Path(model_id)
    if candidate_dir.exists():
        ckpt_dir = candidate_dir
    else:
        download_kwargs: dict[str, str] = {"repo_id": model_id}
        if revision:
            download_kwargs["revision"] = revision
        ckpt_dir = Path(snapshot_download(**download_kwargs))

    module_path = ckpt_dir / "issen_eot.py"
    if not module_path.exists():
        raise FileNotFoundError(f"Expected issen_eot.py inside checkpoint directory: {ckpt_dir}")

    spec = importlib.util.spec_from_file_location("issen_eot_hf_module", module_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load module spec from {module_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    resolved_device = device or ("cuda:0" if torch.cuda.is_available() else "cpu")
    # Keep compile_layers=False: per-layer torch.compile in PyTorch 2.6+ can skip
    # register_forward_hook taps on mid-layer acoustic features.
    return module.IssenEotPredictor(ckpt_dir, device=resolved_device, compile_layers=False)
