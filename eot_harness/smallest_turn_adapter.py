"""Streaming adapter for Smallest AI Controller v1, smallest.ai's hosted end-of-turn model.

Each turn is scored with one stateless ``POST /v1/turn-taking/eot``: the turn's audio (16 kHz
PCM16) and its language in, time-stamped end-of-turn scores out, each depending only on the audio
up to its own time. The request carries nothing else (unit tests assert this), so the service
cannot know where the harness will read.

Requires SMALLEST_TURN_API_KEY and SMALLEST_TURN_BASE_URL, both issued by smallest.ai.
"""

from __future__ import annotations

import asyncio
import base64
import os
import random
from typing import Any

import numpy as np

from .io import DEFAULT_INFERENCE_INTERVAL, decode_audio
from .languages import normalize_language_code, row_language
from .streaming_stt import (
    SAMPLE_RATE,
    build_event_prediction_rows,
    resample_audio,
    resolve_api_key,
)

TURN_PATH = "/v1/turn-taking/eot"
# The languages the model serves.
LANGUAGES = ("en", "hi")
# Busy or a transient server error: a fresh request may succeed.
_RETRY_STATUS = (408, 429, 500, 502, 503, 504)


class SmallestTurnHTTPError(RuntimeError):
    """A non-200 response from the endpoint, tagged with its HTTP status."""

    def __init__(self, status: int, detail: str) -> None:
        super().__init__(f"smallest.ai turn-taking returned HTTP {status}: {detail[:400]}")
        self.status = status


class SmallestTurnAdapter:
    """Smallest AI Controller v1, scored with one stateless POST per turn."""

    display_name = "Smallest AI Controller v1"

    def __init__(
        self,
        *,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str = "controller-v1",
        concurrency: int = 8,
        max_retries: int = 6,
        retry_backoff: float = 2.0,
        timeout: float = 120.0,
    ) -> None:
        if concurrency <= 0 or timeout <= 0:
            raise ValueError("concurrency and timeout must be positive")
        if max_retries < 0 or retry_backoff < 0:
            raise ValueError("retry settings must be non-negative")
        self._api_key = api_key
        self._base_url = base_url
        self.model = model
        self.concurrency = int(concurrency)
        self.max_retries = int(max_retries)
        self.retry_backoff = float(retry_backoff)
        self.timeout = float(timeout)

    @property
    def adapter_id(self) -> str:
        return f"smallestai/{self.model}"

    def supports_language(self, lang_code: str) -> bool:
        return normalize_language_code(lang_code) in LANGUAGES

    async def predict_turn(
        self,
        row: dict[str, Any],
        *,
        inference_interval: float = DEFAULT_INFERENCE_INTERVAL,
    ) -> dict[str, Any]:
        api_key = self._api_key or resolve_api_key("SMALLEST_TURN_API_KEY")
        language = row_language(row)
        if language not in LANGUAGES:
            raise ValueError(f"Unsupported language {language!r} on row {row.get('id')!r}.")
        base_url = (self._base_url or resolve_api_key("SMALLEST_TURN_BASE_URL")).rstrip("/")
        pcm_bytes, audio_sec = prepare_pcm16_audio(row)
        for attempt in range(self.max_retries + 1):
            try:
                t, p = await self._score(
                    api_key=api_key,
                    base_url=base_url,
                    pcm_bytes=pcm_bytes,
                    language=language,
                )
                break
            except Exception as exc:
                if attempt >= self.max_retries or not _is_retryable(exc):
                    raise
                # Full jitter, so workers rejected together do not retry in lockstep.
                await asyncio.sleep(random.uniform(0.0, self.retry_backoff * 2**attempt))
        events = events_from_steps(row, t, p)
        if not events:
            raise RuntimeError(f"No scores received for row {row['id']!r}.")
        return {
            "id": row["id"],
            "audio_sec": audio_sec,
            "events": events,
            "prediction_rows": build_event_prediction_rows(
                row,
                events,
                inference_interval=inference_interval,
            ),
        }

    async def _score(
        self, *, api_key: str, base_url: str, pcm_bytes: bytes, language: str
    ) -> tuple[np.ndarray, np.ndarray]:
        aiohttp = _import_aiohttp()
        payload = {
            "audio_pcm16_b64": base64.b64encode(pcm_bytes).decode("ascii"),
            "sample_rate": SAMPLE_RATE,
            "language": language,
            "model": self.model,
        }
        headers = {"Authorization": f"Bearer {api_key}"}
        timeout = aiohttp.ClientTimeout(total=self.timeout)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(
                f"{base_url}{TURN_PATH}", json=payload, headers=headers
            ) as resp:
                if resp.status != 200:
                    raise SmallestTurnHTTPError(resp.status, await resp.text())
                body = await resp.json()
        if not isinstance(body, dict):
            raise RuntimeError(f"Response is not a JSON object: {str(body)[:400]}")
        t = np.asarray(body.get("t", []), dtype=np.float64)
        p = np.asarray(body.get("p_eot", []), dtype=np.float64)
        if t.ndim != 1 or t.size == 0 or t.shape != p.shape or np.any(np.diff(t) <= 0):
            raise RuntimeError(f"Malformed response: t {t.shape}, p_eot {p.shape}.")
        if not (np.all(np.isfinite(t)) and np.all(np.isfinite(p))):
            raise RuntimeError("Malformed response: a time or score is not a finite number.")
        return t, p


def events_from_steps(row: dict[str, Any], t: np.ndarray, p: np.ndarray) -> list[dict[str, float]]:
    """One event per score, plus the score held at the start of each silence span: the harness
    reads only events inside a span, and a span may start between two scores."""
    events = [
        {"timestamp": round(float(ti), 6), "p_eot": float(pi)} for ti, pi in zip(t, p, strict=True)
    ]
    for span in row["silence_spans"]:
        start = float(span["start"])
        k = int(np.searchsorted(t, start + 1e-6, side="right")) - 1
        if k >= 0:
            events.append({"timestamp": start, "p_eot": float(p[k])})
    return events


def prepare_pcm16_audio(row: dict[str, Any]) -> tuple[bytes, float]:
    """The row's audio as 16 kHz PCM16: ``round(x * 32768)`` clipped into int16 range."""
    array, orig_sr = decode_audio(row["audio"])
    array = resample_audio(array, orig_sr, SAMPLE_RATE)
    scaled = np.rint(np.clip(array, -1.0, 1.0) * 32768.0)
    pcm = np.clip(scaled, -32768.0, 32767.0).astype(np.int16)
    return pcm.tobytes(), float(len(array) / SAMPLE_RATE)


def _import_aiohttp():
    try:
        import aiohttp
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("SmallestTurnAdapter requires aiohttp") from exc
    return aiohttp


def _is_retryable(exc: BaseException) -> bool:
    if isinstance(exc, SmallestTurnHTTPError):
        return exc.status in _RETRY_STATUS
    if isinstance(exc, (asyncio.TimeoutError, ConnectionError, OSError)):
        return True
    try:
        import aiohttp

        return isinstance(exc, aiohttp.ClientError)
    except ImportError:  # pragma: no cover
        return False
