"""Streaming adapter for Trelis Streaming Transcription 2.5 hosted WebSocket API.

Replays each turn's 16 kHz mono PCM16 audio causally over
``wss://api.trelis.com/v1/audio/transcriptions/stream`` with ``turn_detection=auto``
and records the calibrated ``p_done`` end-of-turn probability emitted on
``turn.eager_end`` and ``turn.end`` events at the elapsed stream time when each
event arrives at the client (matching the Cartesia and AssemblyAI adapters).

The adapter sends only the audio stream and the normalized language code. It never
reads ``row["words"]`` or ``row["messages"]``, and never reads ``row["silence_spans"]``
until after the WebSocket session completes.

Requires ``TRELIS_API_KEY`` in ``eot_harness/.env`` or the environment.
"""

from __future__ import annotations

import asyncio
import json
import os
import time
from collections.abc import Callable
from typing import Any
from urllib.parse import urlencode

from .io import DEFAULT_INFERENCE_INTERVAL
from .languages import normalize_language_code, supports_language_code
from .streaming_stt import (
    DEFAULT_CHUNK_MS,
    SAMPLE_RATE,
    build_event_prediction_rows,
    chunk_size_bytes,
    import_websockets,
    prepare_pcm16_audio,
    resolve_api_key,
)

DEFAULT_BASE_URL = "wss://api.trelis.com"
STREAM_PATH = "/v1/audio/transcriptions/stream"
DEFAULT_MODEL = "streaming-transcription"
DEFAULT_CONCURRENCY = 8
DEFAULT_MAX_RETRIES = 3
DEFAULT_CLOSE_TIMEOUT_S = 20.0

# All 14 livekit/eot-bench languages are served natively by streaming-transcription (2.5).
TRELIS_SUPPORTED_LANGUAGES: frozenset[str] = frozenset(
    {"ar", "de", "en", "es", "fr", "hi", "id", "it", "ja", "ko", "nl", "pt", "tr", "zh"}
)


class _TrelisStreamError(RuntimeError):
    """Transient WebSocket error from the Trelis streaming endpoint."""


class TrelisStreamingAsrAdapter:
    """Replay full turns through Trelis Streaming Transcription 2.5 and map p_done to span scores."""

    display_name = "Trelis Streaming Transcription 2.5"

    def __init__(
        self,
        *,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str = DEFAULT_MODEL,
        chunk_ms: int = DEFAULT_CHUNK_MS,
        concurrency: int = DEFAULT_CONCURRENCY,
        max_retries: int = DEFAULT_MAX_RETRIES,
        close_timeout_s: float = DEFAULT_CLOSE_TIMEOUT_S,
        pace_realtime: bool = True,
        clock: Callable[[], float] = time.perf_counter,
    ) -> None:
        if not model:
            raise ValueError("model must be a non-empty string")
        if chunk_ms <= 0:
            raise ValueError("chunk_ms must be positive")
        if concurrency <= 0:
            raise ValueError("concurrency must be positive")
        if max_retries < 0:
            raise ValueError("max_retries must be non-negative")
        if close_timeout_s <= 0:
            raise ValueError("close_timeout_s must be positive")

        self._api_key = api_key
        self._base_url = (base_url or os.environ.get("TRELIS_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
        self.model = model
        self.chunk_ms = int(chunk_ms)
        self.concurrency = int(concurrency)
        self.max_retries = int(max_retries)
        self.close_timeout_s = float(close_timeout_s)
        self.pace_realtime = bool(pace_realtime)
        self._clock = clock

    @property
    def adapter_id(self) -> str:
        return f"trelis/{self.model}"

    def supports_language(self, lang_code: str) -> bool:
        return supports_language_code(lang_code, TRELIS_SUPPORTED_LANGUAGES)

    def _resolve_key(self) -> str:
        if self._api_key:
            return self._api_key
        return resolve_api_key("TRELIS_API_KEY")

    def _build_ws_url(self, *, language_hint: str | None) -> str:
        params: dict[str, str] = {
            "model": self.model,
            "encoding": "pcm_s16le",
            "sample_rate": str(SAMPLE_RATE),
            "turn_detection": "auto",
            "include_fillers": "true",
            "silence_backstop_s": "30.0",
        }
        if language_hint:
            params["language"] = language_hint
        return f"{self._base_url}{STREAM_PATH}?{urlencode(params)}"

    async def predict_turn(
        self,
        row: dict[str, Any],
        *,
        inference_interval: float = DEFAULT_INFERENCE_INTERVAL,
    ) -> dict[str, Any]:
        language = normalize_language_code(row["language"]) if "language" in row and row["language"] else None
        if language and not self.supports_language(language):
            raise RuntimeError(
                f"Unsupported language for {self.model} on row {row.get('id')!r}: {language!r}. "
                f"Supported languages: {sorted(TRELIS_SUPPORTED_LANGUAGES)}"
            )

        api_key = self._resolve_key()
        for attempt in range(self.max_retries + 1):
            try:
                return await self._replay_turn(
                    row,
                    api_key,
                    inference_interval=inference_interval,
                    language_hint=language,
                )
            except _TrelisStreamError:
                if attempt >= self.max_retries:
                    raise
                await asyncio.sleep(float(attempt + 1))
        raise AssertionError("unreachable")

    async def _replay_turn(
        self,
        row: dict[str, Any],
        api_key: str,
        *,
        inference_interval: float,
        language_hint: str | None,
    ) -> dict[str, Any]:
        websockets = import_websockets()
        audio_bytes, total_audio_sec = prepare_pcm16_audio(row, sample_rate=SAMPLE_RATE)
        step_bytes = chunk_size_bytes(sample_rate=SAMPLE_RATE, chunk_ms=self.chunk_ms)
        url = self._build_ws_url(language_hint=language_hint)
        events: list[dict[str, Any]] = []

        try:
            async with websockets.connect(
                url,
                additional_headers={"Authorization": f"Bearer {api_key}"},
                max_size=None,
                ping_interval=20,
                ping_timeout=20,
            ) as ws:
                started = self._clock()
                recv_task = asyncio.create_task(
                    _recv_trelis_events(
                        ws,
                        row_id=row["id"],
                        events=events,
                        started=started,
                        clock=self._clock,
                    )
                )
                try:
                    chunk_s = self.chunk_ms / 1000.0
                    for idx, offset in enumerate(range(0, len(audio_bytes), step_bytes)):
                        await ws.send(audio_bytes[offset : offset + step_bytes])
                        if self.pace_realtime:
                            target = started + (idx + 1) * chunk_s
                            delay = target - self._clock()
                            if delay > 0:
                                await asyncio.sleep(delay)
                    await ws.send("done")
                    await asyncio.wait_for(recv_task, timeout=self.close_timeout_s)
                except asyncio.TimeoutError as exc:
                    recv_task.cancel()
                    raise _TrelisStreamError(f"Timed out waiting for Trelis done on {row['id']!r}.") from exc
                except Exception:
                    recv_task.cancel()
                    raise
        except _TrelisStreamError:
            raise
        except Exception as exc:
            raise _TrelisStreamError(f"Trelis WebSocket error for {row['id']!r}: {exc}") from exc

        return {
            "id": row["id"],
            "audio_sec": total_audio_sec,
            "events": events,
            "prediction_rows": build_event_prediction_rows(
                row,
                events,
                inference_interval=inference_interval,
            ),
        }


async def _recv_trelis_events(
    ws: Any,
    *,
    row_id: Any,
    events: list[dict[str, Any]],
    started: float,
    clock: Callable[[], float] = time.perf_counter,
) -> None:
    async for raw in ws:
        if isinstance(raw, bytes):
            continue
        ev = json.loads(raw)
        etype = ev.get("type")
        if etype == "error":
            raise _TrelisStreamError(f"Trelis error for row {row_id!r}: {ev.get('code') or ev}")
        if etype == "done":
            return
        if etype in ("turn.eager_end", "turn.end"):
            p_done = ev.get("p_done")
            if p_done is not None:
                received_audio_sec = max(0.0, float(clock() - started))
                events.append(
                    {
                        "type": etype,
                        "timestamp": received_audio_sec,
                        "audio_cursor_s": ev.get("audio_cursor_s"),
                        "p_eot": max(0.0, min(1.0, float(p_done))),
                    }
                )
