from __future__ import annotations

import asyncio
import json

import numpy as np
import pytest
import websockets

from eot_harness.sprag_turns_adapter import (
    SESSION_CONFIG,
    ReadingError,
    SpragTurnsAdapter,
    agent_text,
    query_timestamps,
)


class FakeTurnsServer:
    """A /v1/turns double in client turn detection mode: answers each reading.request on the audio received."""

    def __init__(self, probabilities=None, *, fail_first=None, refuse=False):
        self.probabilities = list(probabilities) if probabilities is not None else None
        self.fail_first = fail_first
        self.refuse = refuse
        self.sessions = 0
        self.path = None
        self.headers = None
        self.messages: list[dict] = []
        self.requests: list[tuple[str, int]] = []
        self.audio_bytes = 0

    async def handle(self, ws):
        self.sessions += 1
        self.path = ws.request.path
        self.headers = ws.request.headers
        self.audio_bytes = 0
        async for message in ws:
            if isinstance(message, bytes):
                self.audio_bytes += len(message)
                continue
            event = json.loads(message)
            self.messages.append(event)
            kind = event["type"]
            if kind == "session.update":
                if self.refuse:
                    await ws.send(json.dumps({"type": "error", "error": {"message": "bad session"}}))
                    return
                await ws.send(json.dumps({"type": "session.updated", "session": event["session"]}))
            elif kind == "reading.request":
                self.requests.append((event["id"], self.audio_bytes))
                if self.fail_first is not None:
                    code, self.fail_first = self.fail_first, None
                    await ws.send(
                        json.dumps({"type": "reading.failed", "id": event["id"], "error": {"code": code}})
                    )
                    continue
                probability = self.probabilities.pop(0) if self.probabilities else 0.5
                await ws.send(json.dumps({"type": "turn.invocation"}))
                await ws.send(
                    json.dumps(
                        {
                            "type": "reading.result",
                            "id": event["id"],
                            "probability": probability,
                            "audio_window_end": self.audio_bytes / (16000 * 2),
                        }
                    )
                )
            elif kind == "session.close":
                await ws.send(json.dumps({"type": "session.closed", "usage": {"invocations": len(self.requests)}}))
                return


def _row(**over):
    row = {
        "id": "turn-1",
        "audio": {"array": np.zeros(16000, dtype=np.float32), "sampling_rate": 16000},
        "silence_spans": [{"start": 0.1, "end": 0.9}],
        "messages": [
            {"role": "user", "content": "earlier question"},
            {"role": "assistant", "content": "how can I help?"},
        ],
        "words": [{"word": "leaked", "end": 0.4}],
    }
    row.update(over)
    return row


def _replay(server: FakeTurnsServer, row=None, **adapter_kw):
    async def run():
        async with websockets.serve(server.handle, "127.0.0.1", 0) as srv:
            port = srv.sockets[0].getsockname()[1]
            adapter = SpragTurnsAdapter(
                url=f"ws://127.0.0.1:{port}/v1/turns", chunk_ms=20, retry_backoff=0.0, **adapter_kw
            )
            return await adapter.predict_turn(row or _row())

    return asyncio.run(run())


@pytest.fixture(autouse=True)
def _api_key(monkeypatch):
    monkeypatch.setenv("SPRAG_API_KEY", "test-key")


# ---- identity ---------------------------------------------------------------


def test_defaults():
    adapter = SpragTurnsAdapter()
    assert adapter.adapter_id == "sprag/sprag-turns"
    assert adapter.display_name == "Sprag Turns"
    assert adapter.url == "wss://api.sprag.ai/v1/turns"
    assert adapter.chunk_ms == 100
    assert adapter.concurrency == 4


def test_supports_every_benchmark_language():
    adapter = SpragTurnsAdapter()
    assert adapter.supports_language("en")
    assert adapter.supports_language("de")
    assert not adapter.supports_language("xx")


def test_constructor_validation():
    for kwargs in (
        {"model": ""},
        {"chunk_ms": 0},
        {"concurrency": 0},
        {"predict_timeout": 0},
        {"max_retries": -1},
        {"retry_backoff": -1},
    ):
        with pytest.raises(ValueError):
            SpragTurnsAdapter(**kwargs)


def test_missing_api_key_raises(monkeypatch):
    monkeypatch.delenv("SPRAG_API_KEY")
    with pytest.raises(RuntimeError, match="SPRAG_API_KEY"):
        asyncio.run(SpragTurnsAdapter().predict_turn(_row()))


def test_agent_text_is_the_last_assistant_message():
    assert agent_text(_row()["messages"]) == "how can I help?"
    assert agent_text([{"role": "user", "content": "hi"}]) == ""
    assert agent_text([{"role": "assistant", "content": None}]) == ""
    assert agent_text(None) == ""


def test_query_timestamps_are_the_harness_grid_of_every_long_enough_silence_span():
    row = _row(silence_spans=[{"start": 0.1, "end": 0.35}, {"start": 0.5, "end": 0.55}, {"start": 0.6, "end": 0.8}])
    assert query_timestamps(row, 0.1) == [0.1, 0.2, 0.3, 0.35, 0.6, 0.7, 0.8]


# ---- replay against a fake server ---------------------------------------------------


def test_the_session_uses_client_turn_detection():
    server = FakeTurnsServer()
    _replay(server)
    assert server.messages[0] == {"type": "session.update", "session": SESSION_CONFIG}
    assert SESSION_CONFIG == {"turn_detection": None}


def test_request_carries_model_and_key():
    server = FakeTurnsServer()
    _replay(server)
    assert server.path == "/v1/turns?model=sprag-turns"
    assert server.headers["Authorization"] == "Bearer test-key"


def test_only_the_agent_message_is_sent_never_the_in_progress_words():
    """Sprag Turns must not see the words of the turn it is asked to judge."""
    server = FakeTurnsServer()
    _replay(server)
    context = [m for m in server.messages if m["type"] == "context.update"]
    assert context == [{"type": "context.update", "agent_text": "how can I help?"}]
    assert "leaked" not in json.dumps(server.messages)


def test_each_grid_point_is_read_once_on_exactly_the_audio_up_to_it():
    server = FakeTurnsServer()
    _replay(server)
    grid = query_timestamps(_row(), 0.1)
    assert [audio for _, audio in server.requests] == [int(round(t * 16000)) * 2 for t in grid]
    assert len({request_id for request_id, _ in server.requests}) == len(grid)
    assert server.messages[-1] == {"type": "session.close"}


def test_readings_become_prediction_rows_at_the_grid_points():
    grid = query_timestamps(_row(), 0.1)
    probabilities = [round(0.1 * i, 2) for i in range(len(grid))]
    result = _replay(FakeTurnsServer(probabilities))
    assert [e["timestamp"] for e in result["events"]] == grid
    assert [e["p_eot"] for e in result["events"]] == probabilities
    rows = result["prediction_rows"]
    assert [r["p_eot"] for r in rows] == probabilities
    assert {r["label"] for r in rows} == {"eot"}
    assert result["audio_sec"] == pytest.approx(1.0)


def test_a_failed_reading_retries_the_turn_on_a_fresh_session():
    server = FakeTurnsServer(fail_first="reading_failed")
    result = _replay(server)
    assert server.sessions == 2
    assert len(result["events"]) == len(query_timestamps(_row(), 0.1))


def test_a_reading_refused_for_its_request_raises_without_retrying():
    server = FakeTurnsServer(fail_first="insufficient_audio")
    with pytest.raises(ReadingError, match="insufficient_audio"):
        _replay(server)
    assert server.sessions == 1


def test_a_refused_session_raises():
    with pytest.raises(ReadingError, match="bad session"):
        _replay(FakeTurnsServer(refuse=True))
