from __future__ import annotations

import asyncio
import json
from typing import Any
from urllib.parse import urlencode

from .io import DEFAULT_INFERENCE_INTERVAL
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
SESSION_CONFIG = {"eot_threshold": 1.0, "min_silence_ms": 0, "eot_timeout_ms": 60000}


class SpragTurnsAdapter:
    """Replay full turns through Sprag Turns and score its end-of-turn readings."""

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
        websockets = import_websockets()
        audio_bytes, audio_sec = prepare_pcm16_audio(row, sample_rate=SAMPLE_RATE)
        chunk_size = chunk_size_bytes(sample_rate=SAMPLE_RATE, chunk_ms=self.chunk_ms)
        events: list[dict[str, Any]] = []

        async with websockets.connect(
            f"{self.url}?{urlencode({'model': self.model})}",
            additional_headers={"Authorization": f"Bearer {resolve_api_key('SPRAG_API_KEY')}"},
            max_size=None,
            ping_interval=20,
            ping_timeout=20,
        ) as ws:
            await ws.send(json.dumps({"type": "session.update", "session": SESSION_CONFIG}))
            await ws.send(
                json.dumps(
                    {
                        "type": "context.update",
                        "agent_text": agent_text(row.get("messages")),
                    }
                )
            )
            recv_task = asyncio.create_task(_recv_events(ws, row_id=row["id"], events=events))
            for start in range(0, len(audio_bytes), chunk_size):
                if recv_task.done():
                    break
                await ws.send(audio_bytes[start : start + chunk_size])
                await asyncio.sleep(self.chunk_ms / 1000.0)
            if not recv_task.done():
                await ws.send(json.dumps({"type": "session.close"}))
            try:
                await asyncio.wait_for(recv_task, timeout=15.0)
            except TimeoutError as exc:
                raise RuntimeError(f"Timed out waiting for Sprag Turns to close {row['id']!r}.") from exc

        return {
            "id": row["id"],
            "audio_sec": audio_sec,
            "events": events,
            "prediction_rows": build_event_prediction_rows(row, events, inference_interval=inference_interval),
        }


def agent_text(messages: list[dict[str, Any]] | None) -> str:
    """Return the agent's last message, the only context Sprag Turns takes."""
    for message in reversed(messages or []):
        if message.get("role") == "assistant":
            return str(message.get("content") or "")
    return ""


def turn_update_event(data: dict[str, Any]) -> dict[str, Any] | None:
    """Map a ``turn.update`` reading to an event timed by the end of the audio it scored."""
    if data.get("type") != "turn.update" or data.get("probability") is None:
        return None
    return {
        "event": "TurnUpdate",
        "timestamp": float(data["audio_window_end"]),
        "p_eot": float(data["probability"]),
    }


async def _recv_events(ws, *, row_id: Any, events: list[dict[str, Any]]) -> None:
    async for message in ws:
        data = json.loads(message)
        if data.get("type") == "error":
            raise RuntimeError(f"Sprag Turns error for row {row_id!r}: {data}")
        if data.get("type") == "session.closed":
            return
        event = turn_update_event(data)
        if event is not None:
            events.append(event)
    raise ConnectionError(f"Sprag Turns closed before session.closed for row {row_id!r}.")
