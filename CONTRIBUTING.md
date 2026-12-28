# Contributing to eot-bench

The most common contribution is a new model on the benchmark. To add one, open
a pull request that adds an adapter: a small wrapper that lets the harness
score your model or API.

## Add a model

1. Open a pull request with the adapter. See
   [what the pull request contains](#what-the-pull-request-contains).
2. For a hosted model, email a test key to
   [chenghao.mou@livekit.io](mailto:chenghao.mou@livekit.io). See
   [test keys](#test-keys).
3. We run the adapter and publish the results. We reproduce the run on the
   full validation split before a model goes on the
   [leaderboard](https://livekit.com/benchmarks/eot-bench).

## What the pull request contains

### The adapter

Add one module, `eot_harness/<model>_adapter.py`. The "Adapter Contracts"
block under [Setup](README.md#setup) in the README gives the two interfaces:

- A batch adapter defines `predict_batch(batch)`. Use it for a local model
  that scores one causal audio prefix at a time.
- A streaming adapter defines `predict_turn(row, *, inference_interval)`. Use
  it for an API, or for a model that makes one pass over the turn.

[`inworld_sava_adapter.py`](eot_harness/inworld_sava_adapter.py) is a short
example of a local model, and [`baton_adapter.py`](eot_harness/baton_adapter.py)
of a hosted one.

The adapter must follow these rules:

- **Stay causal.** The score at a timestamp uses only the audio up to that
  timestamp. Do not send the words of the turn under judgement. Earlier
  `messages` are allowed as context.
- **Disclose look-ahead first.** If your model or service uses audio after a
  timestamp to score that timestamp, say so at the top of the pull request
  description, and state how much later audio it uses. You can send the whole
  turn in one request if each score is still causal. We trust what you state
  here and do not audit each model for look-ahead.
- **Pin the model.** Pin the weights revision or the API model name, and put
  it in `adapter_id`, so that a later run scores the same model.
- **Set `display_name`.** The reports and the leaderboard show this name.
- **Set `score_point` only if the model needs it.** Set it when the model
  gives its answer at one fixed silence duration. Without it, metrics sweep the
  full score trace.
- **Declare the languages.** Define `supports_language(lang_code)`. The harness
  skips the languages that the model does not support.
- **Import heavy dependencies lazily.** Import model runtimes and provider
  SDKs inside the functions that use them. Do not add them to the core
  dependencies in `pyproject.toml`.
- **Read credentials from the environment.** Add the variable name to
  [`eot_harness/.env.example`](eot_harness/.env.example) and to the key list in
  the README. Never commit a key.

### Tests

Add `tests/test_<model>_adapter.py`. The tests must run with no network, no
weights, and no key, so replace the model or the client with a fake. Cover how
the adapter maps model output to `p_eot` at each prediction timestamp.

```bash
python -m pip install -e ".[dev]"
pytest
```

### Documentation

Add the adapter to the list of built-in adapters in the README, and describe
it there:

- What the model is, with links, and its license.
- What it reads: audio only, or audio and message history.
- Which benchmark languages it supports.
- How to install its dependencies and the command that runs it.

### Your results

Run the adapter and put the numbers in the pull request description. A hosted
model can start with a small run:

```bash
eot-harness predict-streaming \
  --path livekit/eot-bench-data \
  --name en \
  --split validation \
  --adapter eot_harness.<model>_adapter:<Model>Adapter \
  --output-dir output \
  --limit 20
```

Remove `--limit` for the full English run, and use `--name all` for every
supported language. A batch adapter uses `eot-harness predict` with the same
arguments, without `--limit`. Then compute metrics and build the comparison
report as the README describes.

You do not need to commit the files under `output/`. We regenerate the run
artifacts, the comparison reports, and the leaderboard data from our own run.

## Test keys

We cannot reproduce a hosted model without access to it. Email a test key to
[chenghao.mou@livekit.io](mailto:chenghao.mou@livekit.io) and name the pull
request in the message.

- The key needs enough quota for the full validation split: about 7,300 turns
  across 14 languages, and more for a second run.
- Send the key by email only. Do not put it in the pull request, in an issue,
  or in a comment.
- We use the key only to run this benchmark. You can revoke it after the
  results are published. Tell us if you do, because we cannot run the model
  again without it.

Open-weight models need no key. Make sure that the weights and the model
package are public, and that the adapter pins both.

## Other changes

For a bug fix or a change to the harness, open a pull request with a test that
fails without the change.
