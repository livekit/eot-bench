"""Streaming adapter for Sprag Turns in manual mode.

For each scored silence-span grid point the adapter streams the turn's audio up to that timestamp and sends a
``reading.request``, so every ``p(eot)`` reflects exactly the causal audio the harness exposes and the grid points
are the harness's own, not the server VAD's. The session opens with ``mode: "manual"``, so the server runs no
VAD or reading policy of its own; it answers each request with ``reading.result`` or ``reading.failed``. The agent's
last message is sent once as context. Any failure fails the turn.
"""

from __future__ import annotations

import asyncio
import json
import math
from collections.abc import AsyncIterator, Iterator
from dataclasses import dataclass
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
SESSION_CONFIG = {"mode": "manual"}
_EPS = 1e-6


@dataclass(frozen=True, slots=True)
class AudioFrame:
    """One frame of a turn's audio, as streamed to Sprag Turns."""

    chunk: bytes
    """PCM16 audio since the previous frame; never empty."""
    timestamp: float
    """Where the frame ends, in seconds from the start of the turn."""
    paused: bool
    """Whether the frame ends on a scored pause grid point, where a reading is requested."""


class ReadingError(RuntimeError):
    """A server error, a failed reading, or a socket closed before its answer."""


class TurnsSocket:
    """A manual-mode Sprag Turns session for one row."""

    def __init__(self, ws, row_id: Any) -> None:
        self.ws = ws
        self.row_id = row_id

    async def events(self) -> AsyncIterator[dict[str, Any]]:
        async for message in self.ws:
            yield json.loads(message)

    async def reading(self, request_id: str) -> float:
        async for event in self.events():
            match event:
                case {"type": "error"}:
                    message = f"Sprag Turns error for row {self.row_id!r}: {event}"
                    raise ReadingError(message)
                case {"type": "reading.result", "id": id_} if id_ == request_id:
                    return float(event["probability"])
                case {"type": "reading.failed", "id": id_} if id_ == request_id:
                    message = f"Sprag Turns reading {request_id} failed for row {self.row_id!r}: {event}"
                    raise ReadingError(message)
                case _:
                    continue

        raise ReadingError(
            f"Sprag Turns closed before reading {request_id} for row {self.row_id!r}."
        )

    async def closed(self) -> None:
        async for event in self.events():
            match event:
                case {"type": "session.closed"}:
                    return
                case _:
                    continue
        raise ReadingError(
            f"Sprag Turns closed before session.closed for row {self.row_id!r}."
        )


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
    ) -> None:
        if not model:
            raise ValueError("model must be a non-empty string")
        if chunk_ms <= 0:
            raise ValueError("chunk_ms must be positive")
        if concurrency <= 0:
            raise ValueError("concurrency must be positive")

        self.model = model
        self.url = url
        self.chunk_ms = int(chunk_ms)
        self.concurrency = int(concurrency)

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
        events = await self._score_events(
            row, audio_bytes, query_timestamps(row, inference_interval)
        )
        return {
            "id": row["id"],
            "audio_sec": audio_sec,
            "events": events,
            "prediction_rows": build_event_prediction_rows(
                row, events, inference_interval=inference_interval
            ),
        }

    async def _score_events(
        self, row: dict[str, Any], audio_bytes: bytes, timestamps: list[float]
    ) -> list[dict[str, Any]]:
        websockets = import_websockets()
        events: list[dict[str, Any]] = []
        async with websockets.connect(
            f"{self.url}?{urlencode({'model': self.model})}",
            additional_headers={
                "Authorization": f"Bearer {resolve_api_key('SPRAG_API_KEY')}"
            },
            max_size=None,
            ping_interval=20,
            ping_timeout=20,
        ) as ws:
            socket = TurnsSocket(ws, row["id"])
            await ws.send(
                json.dumps({"type": "session.update", "session": SESSION_CONFIG})
            )
            await ws.send(
                json.dumps(
                    {
                        "type": "context.update",
                        "agent_text": agent_text(row.get("messages")),
                    }
                )
            )
            for frame in self._audio_frames(audio_bytes, timestamps):
                await ws.send(frame.chunk)

                if not frame.paused:
                    continue

                request_id = f"r{len(events)}"
                await ws.send(json.dumps({"type": "reading.request", "id": request_id}))
                probability = await socket.reading(request_id)
                events.append(
                    {
                        "event": "ReadingResult",
                        "timestamp": frame.timestamp,
                        "p_eot": probability,
                    }
                )
            await ws.send(json.dumps({"type": "session.close"}))
            await asyncio.wait_for(socket.closed(), timeout=15.0)
        return events

    def _audio_frames(
        self, audio_bytes: bytes, timestamps: list[float]
    ) -> Iterator[AudioFrame]:
        total_samples = len(audio_bytes) // 2
        pauses = {
            t: min(total_samples, int(math.floor(t * SAMPLE_RATE + _EPS)))
            for t in timestamps
        }
        chunk_samples = (
            chunk_size_bytes(sample_rate=SAMPLE_RATE, chunk_ms=self.chunk_ms) // 2
        )
        last = max(pauses.values(), default=0)
        ends = [
            (sample / SAMPLE_RATE, sample, False)
            for sample in range(chunk_samples, last, chunk_samples)
            if sample not in pauses.values()
        ]
        ends += [(t, sample, True) for t, sample in pauses.items()]
        sent = 0
        for timestamp, sample, paused in sorted(ends, key=lambda end: end[1]):
            if sample == sent:
                continue
            yield AudioFrame(audio_bytes[sent * 2 : sample * 2], timestamp, paused)
            sent = sample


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
