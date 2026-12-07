"""Streaming adapter for Sprag Turns in client turn detection mode.

For each scored silence-span grid point the adapter streams the turn's audio up to that timestamp and sends a
``reading.request``, so every ``p(eot)`` reflects exactly the causal audio the harness exposes and the grid points
are the harness's own, not the server VAD's. The session opens with ``turn_detection: null``, so the server runs no
VAD or reading policy of its own; it answers each request with ``reading.result`` or ``reading.failed``. The agent's
last message is sent once as context. A failed reading, a dropped socket or a 5xx/408 handshake retries the whole
turn on a fresh session; a 429 gets a longer, exponential budget.
"""

from __future__ import annotations

import asyncio
import json
import math
from typing import Any
from urllib.parse import urlencode

from .io import DEFAULT_INFERENCE_INTERVAL, DEFAULT_MIN_SILENCE, _time_grid
from .languages import supports_any_benchmark_language
from .streaming_stt import (
    DEFAULT_CHUNK_MS,
    SAMPLE_RATE,
    build_event_prediction_rows,
    chunk_size_bytes,
    import_websockets,
    prepare_pcm16_audio,
    resolve_api_key,
)

DEFAULT_URL = "wss://api.sprag.ai/v1/turns"
DEFAULT_MODEL = "sprag-turns"
DEFAULT_CONCURRENCY = 4
DEFAULT_PREDICT_TIMEOUT = 30.0
DEFAULT_MAX_RETRIES = 3
DEFAULT_RETRY_BACKOFF = 1.0
DEFAULT_CAPACITY_RETRIES = 12
CAPACITY_BACKOFF_CAP = 60.0
SESSION_CONFIG = {"turn_detection": None}
_TRANSIENT_STATUS = (408, 429, 500, 502, 503, 504)
_EPS = 1e-6


class SpragTurnsAdapter:
    """Score Sprag Turns' end-of-turn probability at every grid point the harness scores."""

    display_name = "Sprag Turns"

    def __init__(
        self,
        *,
        model: str = DEFAULT_MODEL,
        url: str = DEFAULT_URL,
        chunk_ms: int = DEFAULT_CHUNK_MS,
        concurrency: int = DEFAULT_CONCURRENCY,
        predict_timeout: float = DEFAULT_PREDICT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        retry_backoff: float = DEFAULT_RETRY_BACKOFF,
        capacity_retries: int = DEFAULT_CAPACITY_RETRIES,
    ) -> None:
        if not model:
            raise ValueError("model must be a non-empty string")
        if chunk_ms <= 0:
            raise ValueError("chunk_ms must be positive")
        if concurrency <= 0:
            raise ValueError("concurrency must be positive")
        if predict_timeout <= 0:
            raise ValueError("predict_timeout must be positive")
        if max_retries < 0 or capacity_retries < 0:
            raise ValueError("retry budgets must be non-negative")
        if retry_backoff < 0:
            raise ValueError("retry_backoff must be non-negative")

        self.model = model
        self.url = url
        self.chunk_ms = int(chunk_ms)
        self.concurrency = int(concurrency)
        self.predict_timeout = float(predict_timeout)
        self.max_retries = int(max_retries)
        self.retry_backoff = float(retry_backoff)
        self.capacity_retries = int(capacity_retries)

    @property
    def adapter_id(self) -> str:
        return f"sprag/{self.model}"

    def supports_language(self, lang_code: str) -> bool:
        return supports_any_benchmark_language(lang_code)

    async def predict_turn(
        self,
        row: dict[str, Any],
        *,
        inference_interval: float = DEFAULT_INFERENCE_INTERVAL,
    ) -> dict[str, Any]:
        audio_bytes, audio_sec = prepare_pcm16_audio(row, sample_rate=SAMPLE_RATE)
        timestamps = query_timestamps(row, inference_interval)
        attempt = capacity_attempt = 0
        while True:
            try:
                events = await self._score_events(row, audio_bytes, timestamps)
                break
            except Exception as exc:
                if _status(exc) == 429 and capacity_attempt < self.capacity_retries:
                    await asyncio.sleep(min(CAPACITY_BACKOFF_CAP, self.retry_backoff * 2**capacity_attempt))
                    capacity_attempt += 1
                    continue
                if attempt >= self.max_retries or not _is_transient(exc):
                    raise
                await asyncio.sleep(self.retry_backoff * (attempt + 1))
                attempt += 1

        return {
            "id": row["id"],
            "audio_sec": audio_sec,
            "events": events,
            "prediction_rows": build_event_prediction_rows(row, events, inference_interval=inference_interval),
        }

    async def _score_events(
        self, row: dict[str, Any], audio_bytes: bytes, timestamps: list[float]
    ) -> list[dict[str, Any]]:
        websockets = import_websockets()
        total_samples = len(audio_bytes) // 2
        chunk_samples = chunk_size_bytes(sample_rate=SAMPLE_RATE, chunk_ms=self.chunk_ms) // 2
        events: list[dict[str, Any]] = []
        async with websockets.connect(
            f"{self.url}?{urlencode({'model': self.model})}",
            additional_headers={"Authorization": f"Bearer {resolve_api_key('SPRAG_API_KEY')}"},
            max_size=None,
            ping_interval=20,
            ping_timeout=20,
        ) as ws:
            await ws.send(json.dumps({"type": "session.update", "session": SESSION_CONFIG}))
            await ws.send(json.dumps({"type": "context.update", "agent_text": agent_text(row.get("messages"))}))
            sent = 0
            for index, timestamp in enumerate(timestamps):
                target = min(total_samples, int(math.floor(timestamp * SAMPLE_RATE + _EPS)))
                while sent < target:
                    end = min(sent + chunk_samples, target)
                    await ws.send(audio_bytes[sent * 2 : end * 2])
                    sent = end
                request_id = f"r{index}"
                await ws.send(json.dumps({"type": "reading.request", "id": request_id}))
                probability = await asyncio.wait_for(
                    _await_reading(ws, request_id, row_id=row["id"]), timeout=self.predict_timeout
                )
                events.append({"event": "ReadingResult", "timestamp": float(timestamp), "p_eot": probability})
            await ws.send(json.dumps({"type": "session.close"}))
            await asyncio.wait_for(_await_closed(ws, row_id=row["id"]), timeout=self.predict_timeout)
        return events


def query_timestamps(row: dict[str, Any], inference_interval: float) -> list[float]:
    """Return the grid points the harness scores, matching ``build_event_prediction_rows``."""
    timestamps: set[float] = set()
    for span in row["silence_spans"]:
        start = float(span["start"])
        end = float(span["end"])
        if end - start < DEFAULT_MIN_SILENCE - _EPS:
            continue
        timestamps.update(_time_grid(start, end, inference_interval))
    return sorted(timestamps)


def agent_text(messages: list[dict[str, Any]] | None) -> str:
    """Return the agent's last message, the only context Sprag Turns takes."""
    for message in reversed(messages or []):
        if message.get("role") == "assistant":
            return str(message.get("content") or "")
    return ""


class ReadingError(RuntimeError):
    """A server error or a failed reading; ``transient`` when retrying the turn may succeed."""

    def __init__(self, message: str, *, transient: bool) -> None:
        super().__init__(message)
        self.transient = transient


async def _await_reading(ws, request_id: str, *, row_id: Any) -> float:
    async for message in ws:
        if not isinstance(message, str):
            continue
        data = json.loads(message)
        kind = data.get("type")
        if kind == "error":
            raise ReadingError(f"Sprag Turns error for row {row_id!r}: {data}", transient=False)
        if data.get("id") != request_id:
            continue
        if kind == "reading.result":
            return float(data["probability"])
        if kind == "reading.failed":
            code = (data.get("error") or {}).get("code")
            raise ReadingError(
                f"Sprag Turns reading {request_id} failed for row {row_id!r}: {data}", transient=code == "reading_failed"
            )
    raise ReadingError(f"Sprag Turns closed before reading {request_id} for row {row_id!r}.", transient=True)


async def _await_closed(ws, *, row_id: Any) -> None:
    async for message in ws:
        if isinstance(message, str) and json.loads(message).get("type") == "session.closed":
            return
    raise ReadingError(f"Sprag Turns closed before session.closed for row {row_id!r}.", transient=True)


def _status(exc: BaseException) -> int | None:
    response = getattr(exc, "response", None)
    return getattr(response, "status_code", None) or getattr(exc, "status_code", None)


def _is_transient(exc: BaseException) -> bool:
    if isinstance(exc, ReadingError):
        return exc.transient
    if _status(exc) in _TRANSIENT_STATUS:
        return True
    return isinstance(exc, (ConnectionError, OSError, asyncio.TimeoutError)) or type(exc).__name__.startswith(
        "ConnectionClosed"
    )
