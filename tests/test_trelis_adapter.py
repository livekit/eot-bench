from __future__ import annotations

import asyncio
import json

import numpy as np

from eot_harness import trelis_adapter as mod
from eot_harness.trelis_adapter import TRELIS_SUPPORTED_LANGUAGES, TrelisStreamingAsrAdapter


class _NoPeekRow(dict):
    """Fail if the adapter reads turn text/messages or reads silence_spans before WS ends."""

    spans_open = False

    def _guard(self, key: str) -> None:
        if key in ("words", "messages"):
            raise AssertionError(f"adapter leaked row[{key!r}]")
        if key == "silence_spans" and not self.spans_open:
            raise AssertionError("adapter read silence_spans before finishing WS stream")

    def __getitem__(self, key: str):
        self._guard(key)
        return super().__getitem__(key)

    def get(self, key: str, default=None):
        self._guard(key)
        return super().get(key, default)


class _FakeWebSocket:
    def __init__(self, server_events: list[tuple[float, dict]], *, clock_state: list[float], on_done=None) -> None:
        self._events = list(server_events)
        self._clock_state = clock_state
        self._on_done = on_done
        self.sent: list[bytes | str] = []
        self._idx = 0

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    async def send(self, payload):
        self.sent.append(payload)
        if payload == "done" and self._on_done is not None:
            self._on_done()

    def __aiter__(self):
        return self

    async def __anext__(self):
        if self._idx >= len(self._events):
            raise StopAsyncIteration
        ts, item = self._events[self._idx]
        self._idx += 1
        self._clock_state[0] = ts
        return json.dumps(item)


class _FakeWebsocketsModule:
    def __init__(self, server_events: list[tuple[float, dict]], *, clock_state: list[float], on_done=None) -> None:
        self.server_events = server_events
        self.clock_state = clock_state
        self.on_done = on_done
        self.connect_calls: list[dict] = []
        self.last_ws: _FakeWebSocket | None = None

    def connect(self, url: str, **kwargs):
        self.connect_calls.append({"url": url, "kwargs": kwargs})
        self.last_ws = _FakeWebSocket(self.server_events, clock_state=self.clock_state, on_done=self.on_done)
        return self.last_ws


def _make_row(**over) -> _NoPeekRow:
    row = _NoPeekRow(
        id="turn-1",
        language="en",
        audio={"array": np.zeros(16000 * 3, dtype=np.float32), "sampling_rate": 16000},
        silence_spans=[
            {"start": 1.0, "end": 1.4},
            {"start": 2.0, "end": 2.4},
        ],
        words=[{"word": "secret", "end": 0.9}],
        messages=[{"role": "assistant", "content": "how can I help?"}],
    )
    row.update(over)
    return row


def test_identity_and_all_14_languages():
    adapter = TrelisStreamingAsrAdapter(api_key="tk_test")
    assert adapter.adapter_id == "trelis/streaming-transcription"
    assert adapter.display_name == "Trelis Streaming Transcription 2.5"
    assert not hasattr(adapter, "score_point")
    for lang in TRELIS_SUPPORTED_LANGUAGES:
        assert adapter.supports_language(lang)
    assert adapter.supports_language("EN")
    assert not adapter.supports_language("xx")


def test_predict_turn_maps_p_done_causally_without_peeking(monkeypatch):
    row = _make_row()
    clock_state = [100.0]

    def _unlock():
        row.spans_open = True

    fake_ws = _FakeWebsocketsModule(
        [
            (100.0, {"type": "connected", "model": "streaming-transcription-2.5"}),
            (101.2, {"type": "turn.eager_end", "audio_cursor_s": 0.98, "p_done": 0.25, "text": "hold"}),
            (101.45, {"type": "turn.resume", "audio_cursor_s": 1.45}),
            (102.2, {"type": "turn.eager_end", "audio_cursor_s": 1.98, "p_done": 0.91, "text": "done"}),
            (102.35, {"type": "turn.end", "audio_cursor_s": 1.98, "p_done": 0.91, "text": "done"}),
            (102.4, {"type": "done"}),
        ],
        clock_state=clock_state,
        on_done=_unlock,
    )
    monkeypatch.setattr(mod, "import_websockets", lambda: fake_ws)

    adapter = TrelisStreamingAsrAdapter(
        api_key="tk_live_test",
        pace_realtime=False,
        clock=lambda: clock_state[0],
    )
    out = asyncio.run(adapter.predict_turn(row, inference_interval=0.2))

    assert len(fake_ws.connect_calls) == 1
    call = fake_ws.connect_calls[0]
    assert "model=streaming-transcription&" in call["url"] or call["url"].endswith("model=streaming-transcription")
    assert "language=en" in call["url"]
    assert "turn_detection=auto" in call["url"]
    assert call["kwargs"]["additional_headers"] == {"Authorization": "Bearer tk_live_test"}
    assert fake_ws.last_ws is not None and fake_ws.last_ws.sent[-1] == "done"

    preds = out["prediction_rows"]
    assert [r["timestamp"] for r in preds] == [1.0, 1.2, 1.4, 2.0, 2.2, 2.4]
    assert [r["label"] for r in preds] == ["hold", "hold", "hold", "eot", "eot", "eot"]
    assert [r["p_eot"] for r in preds] == [0.0, 0.25, 0.25, 0.0, 0.91, 0.91]


def test_env_key_resolution(monkeypatch):
    monkeypatch.setenv("TRELIS_API_KEY", "tk_from_env")
    adapter = TrelisStreamingAsrAdapter()
    assert adapter._resolve_key() == "tk_from_env"
