from __future__ import annotations

import asyncio
import base64

import numpy as np
import pytest

from eot_harness import smallest_turn_adapter as mod
from eot_harness.smallest_turn_adapter import (
    SmallestTurnAdapter,
    events_from_steps,
    prepare_pcm16_audio,
)


class FakeHTTP:
    """Minimal aiohttp double: records each request, replays scripted (status, body) pairs."""

    def __init__(self, *responses, on_post=None):
        self._responses = list(responses) or [(200, {"t": [0.1, 0.2], "p_eot": [0.1, 0.2]})]
        self.calls = []
        self._current = None
        self._on_post = on_post

    def ClientTimeout(self, **kw):
        return kw

    def ClientSession(self, **kw):
        return self

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    def post(self, url, *, json=None, headers=None):
        self.calls.append({"url": url, "json": json, "headers": headers})
        if self._on_post:
            self._on_post()
        self._current = self._responses[min(len(self.calls), len(self._responses)) - 1]
        return self

    @property
    def status(self):
        return self._current[0]

    async def json(self):
        return self._current[1]

    async def text(self):
        return str(self._current[1])


class NoPeek(dict):
    """A row that fails the test if the adapter reads the words or messages of the turn, or the
    silence spans before the request has been sent."""

    spans_open = False

    def _check(self, key):
        if key in ("words", "messages"):
            raise AssertionError(f"adapter read row[{key!r}]")
        if key == "silence_spans" and not self.spans_open:
            raise AssertionError("adapter read the silence spans before sending the request")

    def __getitem__(self, key):
        self._check(key)
        return super().__getitem__(key)

    def get(self, key, default=None):
        self._check(key)
        return super().get(key, default)


def _row(**over):
    row = NoPeek(
        id="turn-1",
        language="en",
        audio={"array": np.zeros(16000, dtype=np.float32), "sampling_rate": 16000},
        silence_spans=[{"start": 0.5, "end": 0.9}],
        words=[{"word": "leaked", "end": 0.4}],
        messages=[{"role": "assistant", "content": "how can I help?"}],
    )
    row.update(over)
    return row


def _adapter(**kw):
    return SmallestTurnAdapter(**{"api_key": "k", "base_url": "http://x", **kw})


def _run(adapter, row):
    return asyncio.run(adapter.predict_turn(row))


_REAL_SLEEP = asyncio.sleep


def _install(monkeypatch, http):
    monkeypatch.setattr(mod, "_import_aiohttp", lambda: http)
    monkeypatch.setattr(
        mod.asyncio, "sleep", lambda s: _REAL_SLEEP(0)
    )  # no real back-off waits in tests
    return http


def _open_spans_on_post(row):
    def unlock():
        row.spans_open = True

    return unlock


def test_identity_and_languages():
    adapter = _adapter()
    assert adapter.adapter_id == "smallestai/controller-v1"
    assert adapter.display_name == "Smallest AI Controller v1"
    assert adapter.supports_language("en") and adapter.supports_language("HI")
    assert not adapter.supports_language("de")


def test_sends_only_audio_and_language(monkeypatch):
    row = _row()
    http = _install(monkeypatch, FakeHTTP(on_post=_open_spans_on_post(row)))
    _run(_adapter(), row)
    (call,) = http.calls
    assert call["url"] == "http://x/v1/turn-taking/eot"
    assert call["headers"] == {"Authorization": "Bearer k"}
    assert set(call["json"]) == {"audio_pcm16_b64", "sample_rate", "language", "model"}
    assert call["json"]["sample_rate"] == 16000 and call["json"]["language"] == "en"
    assert call["json"]["model"] == "controller-v1"


def test_base_url_is_required(monkeypatch):
    monkeypatch.delenv("SMALLEST_TURN_BASE_URL", raising=False)
    _install(monkeypatch, FakeHTTP())
    with pytest.raises(RuntimeError, match="SMALLEST_TURN_BASE_URL"):
        _run(SmallestTurnAdapter(api_key="k"), _row())


def test_pcm16_convention():
    row = _row(
        audio={
            "array": np.array([0.5, -1.0, 1.0, 0.25 / 32768], dtype=np.float32),
            "sampling_rate": 16000,
        }
    )
    pcm, sec = prepare_pcm16_audio(row)
    assert np.frombuffer(pcm, dtype=np.int16).tolist() == [16384, -32768, 32767, 0]
    assert sec == pytest.approx(4 / 16000)


def test_events_are_steps_plus_held_score_at_span_start():
    t, p = np.array([0.1, 0.2, 0.45, 0.55]), np.array([0.1, 0.2, 0.7, 0.9])
    events = events_from_steps({"silence_spans": [{"start": 0.5, "end": 0.9}]}, t, p)
    assert events[:4] == [
        {"timestamp": 0.1, "p_eot": 0.1},
        {"timestamp": 0.2, "p_eot": 0.2},
        {"timestamp": 0.45, "p_eot": 0.7},
        {"timestamp": 0.55, "p_eot": 0.9},
    ]
    assert events[4] == {
        "timestamp": 0.5,
        "p_eot": 0.7,
    }  # the latest score at the span start, not a later one


def test_predict_turn_builds_prediction_rows(monkeypatch):
    row = _row()
    _install(
        monkeypatch,
        FakeHTTP((200, {"t": [0.45, 0.55, 0.65], "p_eot": [0.3, 0.6, 0.9]}), on_post=_open_spans_on_post(row)),
    )
    out = _run(_adapter(), row)
    assert out["id"] == "turn-1" and out["audio_sec"] == pytest.approx(1.0)
    assert out["prediction_rows"], "the span should be scored"


def test_retries_busy_then_succeeds(monkeypatch):
    row = _row()
    http = _install(
        monkeypatch,
        FakeHTTP((503, "busy"), (200, {"t": [0.1], "p_eot": [0.5]}), on_post=_open_spans_on_post(row)),
    )
    _run(_adapter(), row)
    assert len(http.calls) == 2


def test_does_not_retry_auth_errors(monkeypatch):
    http = _install(monkeypatch, FakeHTTP((401, "bad key")))
    with pytest.raises(mod.SmallestTurnHTTPError):
        _run(_adapter(), _row())
    assert len(http.calls) == 1


@pytest.mark.parametrize(
    "body",
    [
        {"t": [0.2, 0.1], "p_eot": [0.1, 0.2]},
        {"t": [], "p_eot": []},
        {"t": [0.1, 0.2], "p_eot": [0.1]},
        {"t": [0.1, 0.2], "p_eot": [0.1, float("nan")]},
    ],
)
def test_rejects_malformed_or_unordered_steps(monkeypatch, body):
    _install(monkeypatch, FakeHTTP((200, body)))
    with pytest.raises(RuntimeError):
        _run(_adapter(max_retries=0), _row())


def test_unsupported_language_is_refused(monkeypatch):
    _install(monkeypatch, FakeHTTP())
    with pytest.raises(ValueError):
        _run(_adapter(), _row(language="de"))


def test_payload_audio_round_trips(monkeypatch):
    row = _row(audio={"array": np.full(160, 0.5, np.float32), "sampling_rate": 16000})
    http = _install(monkeypatch, FakeHTTP(on_post=_open_spans_on_post(row)))
    _run(_adapter(), row)
    pcm = base64.b64decode(http.calls[0]["json"]["audio_pcm16_b64"])
    assert np.frombuffer(pcm, dtype=np.int16).tolist() == [16384] * 160
