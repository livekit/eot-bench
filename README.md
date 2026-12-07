# eot-bench

### The open benchmark for end-of-turn detection

[![Live leaderboard](https://img.shields.io/badge/leaderboard-live-2ea44f)](https://livekit.com/benchmarks/eot-bench)
[![Hugging Face Dataset](https://img.shields.io/badge/%F0%9F%A4%97%20Hugging%20Face-Dataset-ffcc4d)](https://huggingface.co/datasets/livekit/eot-bench-data/)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.11%2B-3776ab)](pyproject.toml)

Every voice agent has to answer the same question, over and over, on every
pause: **is the user done talking?** Answer too early and the agent talks over
people; answer too late and the conversation fills with dead air. End-of-turn
(EoT) detection is the difference between an agent that feels like a
conversation and one that feels like a walkie-talkie, and it has been one of the
hardest open problems in voice AI since the first agents shipped.

It has also been hard to measure as a field. There's a lot of strong work on
end-of-turn detection, but no shared, public way to compare it: results come
from different private datasets and different methodologies, which makes them
difficult to reproduce or line up side by side. What's been missing is common
ground.

**eot-bench is that common ground.** It's an open, reproducible benchmark, paired
with the first open [dataset](https://huggingface.co/datasets/livekit/eot-bench-data)
of real human-to-agent conversations in 14 languages. Instead of scoring models
on isolated clips, it evaluates them the way a live voice agent does: at real
pauses, under real latency and interruption budgets. We built it to evaluate
[LiveKit Turn Detector v1](https://livekit.com/blog/solving-end-of-turn-detection),
and we're releasing it so anyone building an EoT model can measure on the same
footing.

## The dataset: real conversations, 14 languages

[**`livekit/eot-bench-data`**](https://huggingface.co/datasets/livekit/eot-bench-data) is
the first open dataset of its kind for end-of-turn detection: **real
human-to-agent user turns**, with **aligned audio and textual context**, across
**14 languages**: Arabic, Chinese, Dutch, English, French, German, Hindi,
Indonesian, Italian, Japanese, Korean, Portuguese, Spanish, and Turkish.

Each row is a user turn from a task-oriented conversation, annotated with every
silence pause of at least 100 ms. Each pause carries a label: `eot` for the true
end of the turn, or `hold` for a mid-turn hesitation the agent should listen
through. That structure is what lets the benchmark score a model on the *actual*
decisions a voice agent faces, rather than on isolated clips. It's freely
available for download and evaluation, Apache-2.0 alongside this repo.

Version 1.1 adds two English cohorts to the original `general` rows. The
`cohort` column names the cohort of each row:

- `accented`: 800 turns of accented English speech.
- `short_turns`: 1,088 short replies such as "Yes, sir." or "Okay. It's". Half
  of them end at the end of the turn. The other half stop at a mid-turn pause,
  so the row has no `eot` pause and its only pause is labeled `hold`.

## Results

LiveKit Turn Detector v1.1 has the fewest false cutoffs at a 300 ms latency
budget in English, and the strongest overall results across all 14 languages.
Explore the full
**[interactive leaderboard »](https://livekit.com/benchmarks/eot-bench)**. Set a
latency or false-cutoff budget and watch every model re-rank on the Pareto
frontier and the per-language heatmap.

<a href="https://livekit.com/benchmarks/eot-bench">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/leaderboard_dark.png">
    <img alt="End-of-turn detection leaderboard: Pareto frontier, ranking, and per-language heatmap" src="assets/leaderboard_light.png">
  </picture>
</a>

The clearest single view is how much dead air each model leaves at a fixed
interruption budget. Tuned to interrupt the user no more than 5% of the time,
how long after the user has actually finished does the agent wait before
responding? Lower means a snappier conversation. (This is endpointing delay, not
model inference time.)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/headline_latency_en_dark.png">
  <img alt="End-of-turn delay at a 5% false-cutoff budget, English" src="assets/headline_latency_en_light.png">
</picture>

English models at four operating points, ordered by false cutoffs at a 300 ms
latency budget (best first). Lower is better on every metric:

| Model | False cutoffs @ 300 ms | False cutoffs @ 600 ms | Latency @ 5% cutoff | Latency @ 10% cutoff |
| --- | ---: | ---: | ---: | ---: |
| **LiveKit Turn Detector v1.1** | **13.4%** | 7.5% | 810 ms | **414 ms** |
| ISSEN-EOT v1.3 | 17.6% | 7.1% | 875 ms | 488 ms |
| Sprag Turns | 19.0% | **6.8%** | **729 ms** | 455 ms |
| Smallest AI Controller v1 | 19.0% | 7.3% | 736 ms | 473 ms |
| p99lab turn-1 | 19.3% | 8.7% | 912 ms | 529 ms |
| Deepgram Flux | 22.3% | 13.5% | 1409 ms | 826 ms |
| LiveKit Turn Detector v1.1-mini | 25.6% | 12.9% | 1124 ms | 738 ms |
| JoinIn AI Baton | 26.1% | 13.6% | 1111 ms | 749 ms |
| p99lab turn-1-mini | 39.6% | 18.7% | 1169 ms | 862 ms |
| ultraVAD | 39.7% | 20.8% | 1321 ms | 891 ms |
| Inworld SAVA | 43.0% | 20.7% | 1299 ms | 885 ms |
| SmartTurn v3.2 | 46.8% | 22.9% | 1384 ms | 956 ms |
| VAP (silent agent) | 63.5% | 29.0% | 1724 ms | 1048 ms |
| Gradium | 79.3% | 23.2% | 1112 ms | 785 ms |
| Cartesia Ink 2 | – | – | 1027 ms | 968 ms |
| AssemblyAI | – | 21.7% | 1381 ms | 906 ms |
| OpenAI GPT Realtime 2 | – | – | 2000 ms | 959 ms |
| Soniox | – | 13.3% | 2000 ms | 789 ms |
| VAD baseline | 79.3% | 33.4% | 1600 ms | 1130 ms |

These English numbers pool the three v1.1 cohorts: `general`, `accented`, and
`short_turns`. The [English comparison report](output/livekit__eot-bench-data__validation__min_silence_100ms/en/comparison/report.md#by-cohort)
has one table per cohort.

A `–` means no policy setting reached that latency budget. The silence-only
**VAD baseline** runs through the identical evaluation, so every learned and
commercial detector is always measured against timing alone. All numbers are
generated from the reproducible artifacts committed under [`output/`](output/).
The [interactive leaderboard](https://livekit.com/benchmarks/eot-bench) adds the
full Pareto frontier and the breakdown across all 14 languages.

## Why false cutoffs vs. latency

A good turn detector has to satisfy two goals that pull against each other.

The first is to **never cut the user off**. Interrupting before someone has
finished a thought is the most jarring failure a voice agent can make, so the
primary objective is to minimize the **false-cutoff rate**: firing on a mid-turn
pause that wasn't actually the end of the turn. The second is to **respond
quickly** once the user *is* done, so the conversation keeps flowing instead of
filling with dead air. That's **latency**: the time the agent waits after a true
turn ending before taking the floor.

Latency here is conversational dead air, not compute. It's how long the policy
holds before it's confident the turn is over, not how fast the model runs
inference. An instant model that waits 600 ms to be sure still shows 600 ms of
latency. Minimizing it means deciding correctly *sooner*, not computing faster.

You can trivially win either goal alone: wait forever and you'll never interrupt;
fire instantly and you'll never lag. What matters is the **tradeoff** between
them. eot-bench measures that tradeoff directly. For every model it sweeps the
endpointing policy, then reports the best latency achievable at a fixed
false-cutoff budget (and vice versa), plus the full Pareto frontier. Lower-left
is better: fewer interruptions, faster responses. A single accuracy score can't
capture this, which is why the benchmark is built around the tradeoff instead.
See [Evaluation Model](#evaluation-model) for the full methodology.

## What's included

- The public turn-level dataset [`livekit/eot-bench-data`](https://huggingface.co/datasets/livekit/eot-bench-data):
  real human-to-agent turns with audio and text context in 14 languages.
- Batch and streaming adapter interfaces for local models and provider APIs,
  with reference adapters for LiveKit Turn Detector v1.1 / v1.1-mini, Deepgram Flux,
  AssemblyAI, Cartesia Ink 2, Gradium, JoinIn AI Baton, Smallest AI Controller v1,
  Soniox, OpenAI GPT Realtime, SmartTurn, ultraVAD, VAP, p99lab turn-1 / turn-1-mini,
  Inworld SAVA, ISSEN-EOT, and Sprag Turns.
- Reproducible prediction artifacts, policy-sweep metrics, Pareto frontiers,
  operating-point tables, and multilingual heatmaps committed under `output/`.
- CLI commands for running a new adapter against one language or every supported
  dataset language, plus a Modal runner for scaled batch jobs.

## Add your model

To put a model on the benchmark, open a pull request that adds an adapter for
it. [CONTRIBUTING.md](CONTRIBUTING.md) lists what the pull request needs and how
to share a test key for a hosted model.

## Quick Start

From the repo root:

```bash
python -m pip install -e ".[dev]"
```

Regenerate the committed English comparison artifacts:

```bash
eot-harness compare-models \
  output/livekit__eot-bench-data__validation__min_silence_100ms/en
```

Regenerate the multilingual operating-point artifacts:

```bash
eot-harness compare-languages \
  output/livekit__eot-bench-data__validation__min_silence_100ms
```

## Evaluation Model

The evaluation is built around the decision an EoT model has to support in a
production voice agent: at each silence, should the assistant respond now or
keep listening? Instead of treating EoT detection as offline classification over
isolated clips, the harness evaluates complete turns as causal silence
decisions, then compares the policies those scores can support.

### Span-Level Decisions

Each dataset row is a human user turn from a task-oriented conversation. The
row includes every silence span of at least 100 ms, and each span has a label.
A span labeled `eot` is the true end of the user's turn. A span labeled `hold`
is a mid-turn pause. Most rows end with an `eot` span. Some short-turn rows stop
at a mid-turn pause, so their last span is labeled `hold` and they have no
`eot` span.

The harness asks each model to score those spans causally. For a prediction at
time `t`, the adapter receives only the audio, transcript context, and messages
that would have been available by `t`. This matters because EoT errors
usually happen at ambiguous pauses inside a real turn, not at isolated clips
where the model can implicitly rely on future context or offline segmentation.

Span-level evaluation turns each user turn into the actual decision points a
voice system sees. A good model assigns high EoT probability to each `eot`
silence while keeping probability low through ordinary hesitations and mid-turn
pauses.

### Policy Sweep and Operating Points

Raw model scores are not enough to compare models. Production systems apply a
policy on top of the score, and that policy determines the user-visible
tradeoff between responding quickly and avoiding false cutoffs. The harness
sweeps the policy space instead of judging one hand-picked threshold or timeout.

The swept policy has three knobs:

1. `threshold`: the EoT confidence needed to end the user turn.
2. `action_delay`: the minimum silence duration before the system is allowed to
   act on the model score.
3. `timeout`: the maximum silence duration the system will hold before ending
   the turn even if the model has not fired.

The harness evaluates these knobs together. Raising `action_delay` can reduce
false interruptions by ignoring short mid-turn pauses, but it adds the same
latency to every correctly detected true turn ending. Raising `timeout` lets the
system tolerate longer mid-turn pauses, but it makes false negatives more
expensive because a missed true end-of-turn leaves the assistant waiting until
the timeout expires.

Comparison reports focus on operating points under explicit false-cutoff and
latency budgets, plus the latency/cutoff Pareto frontier. They also include a
VAD-only baseline evaluated on the same policy grid, so learned EoT models are
compared against silence timing alone.

Scalar classification metrics such as `auc` and `ap` remain available in
per-run diagnostics, but they do not rank models or drive comparison reports.
They answer a different question from deployment behavior and can be misleading
for streaming APIs that expose events after an internal server-side hold or
action delay. Short mid-turn pauses may look correctly rejected without putting
the corresponding latency cost on an explicit policy knob. The policy sweep
keeps that cost visible in the latency/cutoff frontier and named operating
points.

## Scope

The harness expects an existing dataset in the public EoT benchmark schema.
Dataset construction, annotation, VAD extraction, and source-specific ingestion
live outside this package.

Required dataset fields:

- `id`
- `language`
- `audio`
- `silence_spans`

Optional dataset fields:

- `messages`
- `words`
- `cohort`
- `label` on each `silence_spans` entry

`audio` is a Hugging Face [`Audio`](https://huggingface.co/docs/datasets/about_dataset_features#audio-feature)
feature. The harness loads it with the column cast to `Audio(decode=False)` — so
no `torchcodec` runtime decoder is required — and decodes the raw bytes itself
with `soundfile`. Rows may therefore arrive either encoded as `{"bytes": ...}`
or already decoded as `{"array": ..., "sampling_rate": ...}`; the harness handles
both.

`silence_spans` is a list of spans with `start` and `end` seconds. Prediction
generation skips spans shorter than `0.1s`. A span can carry its own `label`,
`hold` or `eot`, and the harness uses that label. A row can therefore end in a
`hold` span when the audio stops at a mid-turn pause. When a span has no
`label`, it is labeled `hold` unless it is the final span in `silence_spans`,
which is labeled `eot`.

If `cohort` is present, the span set records it, and `compare-models` adds one
operating-point table per cohort to the comparison report.

If `messages` is present, it is copied into each causal adapter input. If
`words` is present, the harness appends a current-turn user message containing
words whose `end` time is at or before `timestamp - transcript_lag`. When both
fields are absent, adapters receive an empty `messages` list.

The `language` column is always required. The harness does not interpret the
dataset config name after loading; it writes artifacts under one child directory
per observed row language.

## Setup

From the repo root:

```bash
python -m pip install -e .
```

For local development and tests:

```bash
python -m pip install -e ".[dev]"
```

Runtime dependencies cover the core harness, Hugging Face dataset I/O, the
Modal runner, plotting, and the Deepgram streaming client. `requirements.txt`
mirrors those runtime dependencies for environments that prefer requirements
files. The local LiveKit, Smart Turn, UltraVAD, VAP, p99lab, Inworld SAVA, and ISSEN-EOT model adapters import heavier
model runtimes lazily, such as `livekit-local-inference`, `transformers`,
`onnxruntime`, `torch`, and `torchaudio`. Install those separately for local
model runs, or use the Modal runner presets, which build images with the needed
model dependencies. VAP also has a `vap` install extra; see [VAP](#vap-silent-agent).

The CLI and Modal runner load auth from `eot_harness/.env` with
`python-dotenv`. Copy `eot_harness/.env.example` to `eot_harness/.env` and use
the canonical key names:

```dotenv
HF_TOKEN=...
LIVEKIT_API_KEY=...
LIVEKIT_API_SECRET=...
# Optional: override the inference gateway (e.g. a local server).
# LIVEKIT_INFERENCE_URL=http://localhost:8080/v1
DEEPGRAM_API_KEY=...
ASSEMBLYAI_API_KEY=...
CARTESIA_API_KEY=...
SONIOX_API_KEY=...
XAI_API_KEY=...
SPEECHMATICS_API_KEY=...
OPENAI_API_KEY=...
GRADIUM_API_KEY=...
BATON_API_KEY=...
# Optional: override the Baton endpoint (e.g. a local server).
# BATON_BASE_URL=https://baton.joinin.ai
# Smallest AI Controller v1: the key and the endpoint are both issued by smallest.ai.
SMALLEST_TURN_API_KEY=...
SMALLEST_TURN_BASE_URL=...
SPRAG_API_KEY=...
```

<details>
<summary><b>Batch Prediction</b></summary>

Run a pointwise batch adapter:

```bash
eot-harness predict \
  --path livekit/eot-bench-data \
  --name all \
  --split validation \
  --adapter eot_harness.livekit_turn_detector_mini_adapter:LiveKitTurnDetectorMiniAdapter \
  --output-dir output
```

`--repo-id` and `--subset` remain accepted aliases for `--path` and `--name`.

Useful options:

- `--min-silence-span`: defaults to `0.1` seconds and defines the dataset
  span set for prediction.
- `--batch-size`: defaults to `128`.
- `--inference-interval`: defaults to `0.1` seconds.
- `--transcript-lag`: defaults to `0.5` seconds.
- `--overwrite`: replace an existing model run with the same model options.

Batch prediction writes a span-set parent directory under `--output-dir`:

```text
output/livekit__eot-bench-data__validation__min_silence_100ms/
  en/
    span_set.parquet
    span_set_manifest.json
    live_kit_turn_detector_mini_adapter__<options-hash>/
      predictions.parquet
      manifest.json
  de/
    span_set.parquet
    span_set_manifest.json
    live_kit_turn_detector_mini_adapter__<options-hash>/
      predictions.parquet
      manifest.json
```

The span-set root directory is determined by `path`, `split`, and
`min_silence_span`. The dataset `name` is only passed through to
`load_dataset`; row `language` values determine child directories. The model
directory is determined by the adapter name and a hash of prediction-affecting
model options. The harness validates that each model run's predictions contain
exactly the parent language span set, defined as the unique `(id, span_index)`
pairs.

Adapters expose `supports_language(lang_code)`. When the loaded dataset has
multiple languages, unsupported languages are skipped before inference. With
`--overwrite` unset, complete existing language/model artifacts are skipped too,
so rerunning `--name all` fills only missing supported languages.

Prediction commands log progress to stderr every 30 seconds by default,
including elapsed time, throughput, and ETA. Use `--progress-interval 0` to
disable progress logs.

Each model run writes:

- `predictions.parquet`
- `manifest.json`

`predictions.parquet` has one row per scored timestamp:

- `id`
- `language`
- `span_index`
- `timestamp`
- `silence_dur`
- `p_eot`
- `label`

</details>

<details>
<summary><b>Streaming Prediction</b></summary>

Run a streaming/API adapter:

```bash
eot-harness predict-streaming \
  --path livekit/eot-bench-data \
  --name all \
  --split validation \
  --adapter eot_harness.livekit_turn_detector_adapter:LiveKitTurnDetectorAdapter \
  --output-dir output
```

The LiveKit cloud audio adapter streams each turn to LiveKit Turn Detector v1.1
(the `turn-detector-v1` cloud model in the SDK) over the agent-gateway EOT websocket protocol. For every scored silence-span grid
point it feeds audio up to that timestamp and issues an explicit inference
request, so each `p_eot` reflects exactly the causal audio the harness exposes.
As in the SDK, each request also carries the last assistant message in
`messages` as agent context and the turn length so far as `turn_samples`. The
turn starts 0.5 s before the VAD start of speech, as in the SDK: the adapter
finds the start with the `livekit-local-inference` VAD and the SDK default VAD
options, and it does not send the audio before `max(0, vad_start - 0.5)`. If
the first scored timestamp is not after that point, the adapter does not trim
the turn. It
never sends the words of the turn under judgement.
It requires `LIVEKIT_API_KEY` and `LIVEKIT_API_SECRET`; set `LIVEKIT_INFERENCE_URL`
to target a non-default gateway (e.g. `http://localhost:8080/v1` for a local
server).

The streaming command loads full dataset rows and lets the adapter produce
prediction rows for each turn. It writes the same per-language span-set/model-run
layout as batch prediction and skips complete existing language artifacts when
`--overwrite` is unset. It supports:

- `--concurrency`: defaults to the adapter's `concurrency` attribute, or `1`.
- `--model`: adapter model override when supported.
- `--chunk-ms`: streaming chunk size override when supported.
- `--eot-threshold`: Deepgram Flux EoT threshold override.
- `--limit`: only score the first N dataset rows, useful for API smoke tests.
- `--overwrite`: replace existing language/model run artifacts.
- `--progress-interval`: seconds between stderr progress logs; use `0` to disable.
- `--skip-unsupported-languages`: backward-compatible language skipping flag;
  unsupported rows are filtered before API calls when the adapter exposes
  `supports_language(lang_code)`.
- `--skip-errors`: record failed streaming rows in `skipped.parquet` instead of
  aborting the whole run.

Streaming API adapters require their provider-specific credentials in
`eot_harness/.env`, such as `LIVEKIT_API_KEY`/`LIVEKIT_API_SECRET`,
`DEEPGRAM_API_KEY`, `ASSEMBLYAI_API_KEY`,
`CARTESIA_API_KEY`, `SONIOX_API_KEY`, `XAI_API_KEY`, `SPEECHMATICS_API_KEY`,
`OPENAI_API_KEY`, `GRADIUM_API_KEY`, `BATON_API_KEY`, or `SMALLEST_TURN_API_KEY`
(with `SMALLEST_TURN_BASE_URL`).
The AssemblyAI adapter also accepts `ASSEMBLY_API_KEY` and `ASSEMBLY_AI_KEY` as
local aliases.

Each streaming model run writes:

- `predictions.parquet`
- `events.parquet`
- `manifest.json`
- `summary.json`
- `skipped.parquet`, only when rows are skipped

</details>

<details>
<summary><b>Metrics</b></summary>

Compute metrics from any conforming `predictions.parquet`:

```bash
eot-harness compute-metrics \
  --predictions output/livekit__eot-bench-data__validation__min_silence_100ms/en/live_kit_turn_detector_adapter__OPTIONS_HASH/predictions.parquet \
  --score-point 0.2 \
  --output-dir output/livekit__eot-bench-data__validation__min_silence_100ms/en/live_kit_turn_detector_adapter__OPTIONS_HASH/metrics
```

Metrics output:

- `tradeoff.parquet`
- `summary.json`

Metric defaults:

- `--score-point` defaults to the prediction manifest's `score_point` when
  present. If neither is available, scalar metrics use each span's max score and
  policy metrics use the first threshold crossing in each span.
- `--min-hold-span-duration` defaults to `0.2` seconds.
- `--max-hold-span-duration` defaults to `5.0` seconds.

Only hold spans are filtered by the min/max hold-span duration. True EoT spans
are kept and must have a score. When `--score-point` is set, that score point
must exist on the prediction grid for every span that survives to that duration;
for example, `--score-point 0.2` is compatible with the default `0.1s`
inference interval.

The per-run metric summary includes scalar classification diagnostics (`auc`,
`ap`) and a joint threshold/action-delay/timeout sweep with a VAD-only baseline.
Use the sweep-derived operating points for model comparisons; `auc` and `ap`
are diagnostic only and are intentionally omitted from comparison reports.

</details>

<details>
<summary><b>Model Comparison</b></summary>

Build a comparison report from the per-model metric artifacts under a span-set
directory:

```bash
eot-harness compare-models \
  output/livekit__eot-bench-data__validation__min_silence_100ms/en
```

`compare-models` does not recompute metrics. It discovers model run directories
with `metrics/tradeoff.parquet` and `metrics/summary.json`, validates that their
min/max hold-span duration settings match the command options, orders models by
best mean latency under the 5% false-cutoff budget, and uses `display_name` from
each prediction manifest when present. It writes:

```text
comparison/
  report.md
  pareto_frontier.png
  cutoff_rate_at_latency_budget_300_600ms.png
  latency_at_cutoff_budget_5_10pct.png
```

The report puts the Pareto frontier first, followed by operating-point bar
charts and tables for:

- best cutoff rate at 0.3s and 0.6s latency budgets
- best mean latency at 5% and 10% false-cutoff budgets

Each operating-point table includes the VAD baseline and bolds the best value in
each metric column. The next section contains the full operating-point table.
When `span_set.parquet` has more than one `cohort`, the report ends with a
`By Cohort` section. That section has one operating-point table per cohort,
computed from each model's `predictions.parquet` for the rows of that cohort.
The Markdown report uses GitHub-renderable image references and tables.
`compare-models` does not write parquet or JSON artifacts into `comparison/`;
regenerating the report removes stale comparison-side parquet/JSON files from
older harness versions.

</details>

<details>
<summary><b>Language Comparison</b></summary>

Build operating-point heatmaps across every language directory under a span-set
root:

```bash
eot-harness compare-languages \
  output/livekit__eot-bench-data__validation__min_silence_100ms
```

`compare-languages` reads existing per-language model metrics and does not
recompute predictions or metrics. It writes the same policy operating points
used by `compare-models` into one report:

```text
language_comparison/
  summary.json
  metrics.parquet
  heatmap_best_cutoff_rate_at_0_3s_latency.png
  heatmap_best_cutoff_rate_at_0_6s_latency.png
  heatmap_best_mean_latency_at_5pct_cutoff.png
  heatmap_best_mean_latency_at_10pct_cutoff.png
  report.md
```

The heatmaps use the fully spelled-out operating-point names:

- Best cutoff rate @ 0.3s latency
- Best cutoff rate @ 0.6s latency
- Best mean latency @ 5% cutoff
- Best mean latency @ 10% cutoff

When a language directory includes `span_set.parquet`, the language comparison
also computes a fine-grid VAD baseline so it can appear beside learned and API
models in the heatmaps and metrics table.

</details>

<details>
<summary><b>Adapter Contracts</b></summary>

Adapter references may be written as `module:attribute` or `module.attribute`.
If the referenced attribute is a class, the harness instantiates it with no
arguments.

Batch adapters must define:

```python
class MyAdapter:
    adapter_id = "my-model"
    score_point = 0.2

    def predict_batch(self, batch):
        return [0.0 for _ in batch]
```

Each `batch` item contains:

- `audio`: the causal audio prefix for the prediction timestamp.
- `messages`: the causal message history after transcript-lag handling, or an
  empty list when the dataset has no text fields.

`predict_batch` must return one `p_eot` score per input.

Streaming adapters must define:

```python
class MyStreamingAdapter:
    adapter_id = "my-streaming-model"
    concurrency = 4

    async def predict_turn(self, row, *, inference_interval):
        return {
            "id": row["id"],
            "audio_sec": 0.0,
            "events": [],
            "prediction_rows": [],
        }
```

`prediction_rows` must use the same required score columns as batch
`predictions.parquet`: `id`, `span_index`, `timestamp`, `silence_dur`, `p_eot`,
and `label`. The harness fills `language` from the dataset row when a streaming
adapter omits it.
Streaming adapters can expose `supports_language(lang_code)` and should use
`row["language"]` for provider-specific language hints or request parameters.
Adapters may return `{"skipped": True, "id": ..., "reason": ...}` for skipped
turns.

Built-in adapter examples:

- `eot_harness.livekit_turn_detector_adapter:LiveKitTurnDetectorAdapter`
- `eot_harness.livekit_turn_detector_mini_adapter:LiveKitTurnDetectorMiniAdapter`
- `eot_harness.smart_turn_adapter:SmartTurnAudioAdapter`
- `eot_harness.ultravad_adapter:UltraVADAdapter`
- `eot_harness.vap_adapter:VAPAdapter`
- `eot_harness.deepgram_flux_adapter:DeepgramFluxStreamingAdapter`
- `eot_harness.assemblyai_adapter:AssemblyAIStreamingAdapter`
- `eot_harness.cartesia_adapter:CartesiaStreamingAdapter`
- `eot_harness.soniox_adapter:SonioxStreamingAdapter`
- `eot_harness.openai_realtime_adapter:OpenAIRealtime2Adapter`
- `eot_harness.gradium_adapter:GradiumStreamingAdapter`
- `eot_harness.baton_adapter:BatonAdapter`
- `eot_harness.smallest_turn_adapter:SmallestTurnAdapter`
- `eot_harness.sprag_turns_adapter:SpragTurnsAdapter`
- `eot_harness.p99lab_turn_adapter:P99LabTurn1Adapter`
- `eot_harness.p99lab_turn_adapter:P99LabTurn1MiniAdapter`
- `eot_harness.inworld_sava_adapter:InworldSavaAdapter`
- `eot_harness.issen_eot_adapter:IssenEotStreamingAdapter`
- `eot_harness.issen_eot_adapter:IssenEotAdapter`
- `eot_harness.issen_eot_adapter:IssenEotAudioOnlyAdapter`

Streaming STT adapters produce `p_eot` from the provider's native endpointing
surface. Deepgram Flux and AssemblyAI expose confidence-style scores. Soniox,
Cartesia Ink 2, and OpenAI Realtime semantic VAD currently map endpoint events to binary scores:
`0.0` before the provider endpoint event has fired and `1.0` after it has fired.
The Cartesia adapter uses definitive `turn.end` events from the `ink-2`
automatic-turn endpoint and reads `CARTESIA_API_KEY` from the environment. Ink 2
supports English, French, Hindi, Japanese, and Spanish, and detects the language
itself, so the adapter sends no language parameter.
The AssemblyAI adapter defaults to `universal-streaming-multilingual` with
`min_turn_silence=100`, `max_turn_silence=3000`, and
`end_of_turn_confidence_threshold=0.1` so the harness receives probability-valued
`end_of_turn_confidence` events across AssemblyAI's supported dataset languages.

`GradiumStreamingAdapter` streams 24kHz PCM turns through the Gradium
`stt_streaming` API (`gradium` PyPI package, imported lazily; `pip install
gradium`) and records the VAD inactivity probability
(`msg["vad"][3]["inactivity_prob"]`) from each 80ms `step` message as a
probability-valued `p_eot` score. The recommended end-of-turn condition is
`inactivity_prob > 0.5`, which corresponds to the `0.5` threshold operating
point in the harness metrics. It requires `GRADIUM_API_KEY` and targets
`https://api.gradium.ai/api` by default.

`BatonAdapter` scores each turn with one stateless `POST /v1/turn` to
JoinIn AI Baton, a hosted end-of-turn model. It sends the 16kHz PCM16 audio
and the prior `messages` as context, never the words of the turn under
judgement, and receives the full `p_eot` grid for the turn in one response.
Scores are read at the 0.2s silence point, the same basis as the LiveKit and
SmartTurn adapters. It requires `BATON_API_KEY` and targets
`https://baton.joinin.ai` by default; set `BATON_BASE_URL` to override.

`SmallestTurnAdapter` scores each turn with one stateless
`POST /v1/turn-taking/eot` to Smallest AI Controller v1, smallest.ai's hosted
end-of-turn model. It sends the turn's audio (16kHz PCM16) and its language,
and nothing else, and receives time-stamped end-of-turn scores, each depending
only on the audio up to its own time. No score point is set, so the metrics
sweep the full score trace. It supports English and Hindi. It requires
`SMALLEST_TURN_API_KEY` and `SMALLEST_TURN_BASE_URL`, both issued by smallest.ai:

```bash
eot-harness predict-streaming \
  --path livekit/eot-bench-data \
  --name en \
  --split validation \
  --revision ae834af9e9bddf73d1f550c190aaeb99bf31f523 \
  --adapter eot_harness.smallest_turn_adapter:SmallestTurnAdapter \
  --output-dir output
```

Use `--name hi` for Hindi. The committed validation runs cover all 2,288 English
and 400 Hindi turns, with no skipped turns.

Smallest AI does not offer its end-of-turn models as a standalone service; they
run as part of its voice agents, [Hydra](https://smallest.ai/hydra) and
[Atoms](https://smallest.ai/voice-agents). Smallest AI Controller v1 is used
under smallest.ai's [terms of service](https://smallest.ai/terms-of-service).

`SpragTurnsAdapter` scores each turn with the hosted Sprag Turns model; see
[Sprag Turns](#sprag-turns).

`P99LabTurn1Adapter` and `P99LabTurn1MiniAdapter` score each prediction with
the open-weight p99lab models; see [p99lab turn-1 and turn-1-mini](#p99lab-turn-1-and-turn-1-mini).

`InworldSavaAdapter` scores each turn with the open-weight Inworld SAVA
model; see [Inworld SAVA](#inworld-sava).

Use `IssenEotStreamingAdapter` for [ISSEN-EOT](#issen-eot) with elapsed silence.
The two batch adapters provide raw contextual and audio-only scores.

`LiveKitTurnDetectorAdapter` is a streaming adapter that scores each turn
with the LiveKit Turn Detector v1.1 cloud model (`turn-detector-v1` in the SDK) over the
agent-gateway EOT websocket, with the prior assistant message as context;
run it with `predict-streaming` and `LIVEKIT_API_KEY`/`LIVEKIT_API_SECRET`.

UltraVAD currently supports `--batch-size 1` only.

`LiveKitTurnDetectorMiniAdapter` scores LiveKit Turn Detector v1.1-mini
(`turn-detector-v1-mini` in the SDK) on-device with `livekit-local-inference`
0.3.0 or later, and raises an error on older releases. For each timestamp it
feeds the last 2.0 s of the turn and the turn length so far as `turn_samples`,
as the SDK does. The turn starts at `max(0, vad_start - 0.5)`, the same point as
for the cloud adapter.
It parallelizes calls to the public local-inference
interface with up to 8 worker threads by default. Set
`LIVEKIT_TURN_DETECTOR_MINI_WORKERS=1` for single-threaded runs, or another positive
integer to tune local throughput.

The LiveKit text adapters in `eot_harness.livekit_text_adapter` are deprecated and
kept only for old comparisons.

Text fields are model-specific requirements, not global schema requirements.
UltraVAD, JoinIn AI Baton, LiveKit Turn Detector v1.1, and the contextual
ISSEN-EOT adapters consume previous assistant text when `messages` is present.
Deprecated LiveKit text adapters need transcript text from `words` and/or
`messages`.

</details>

### VAP (silent agent)

`VAPAdapter` uses the `oto.ckpt` checkpoint from
[`viks66/VAP_checkpoints`](https://huggingface.co/viks66/VAP_checkpoints/tree/b9aa0ba1718221153e04ef343c7f3b8cf84bfbc3),
the default checkpoint in [TurnBench's VAP baseline](https://github.com/SesameAILabs/turnbench/tree/e02d547803fd0e45221afcaeb1cd24b61ae7568e/baselines/vap).
The adapter runs the two-speaker model with user audio in channel 0 and zeros
in channel 1. It ignores text history. The score is `1 - p_now[user]` at the
last model frame, using the same probability aggregation as TurnBench.

Each prediction uses only the audio available at its timestamp. The adapter
resamples to 16 kHz and keeps up to 20 seconds of recent user audio. It adds
no silence after the audio. Prefixes shorter than one 20 ms frame receive
silence on the left. Inputs are scored individually, so other items in the
batch do not change their padding or scores. Metrics sweep the full score
trace; the adapter does not set a fixed `score_point` or reuse TurnBench's
tuned threshold.

The committed validation run covers all 14 languages: 125,703 prediction
points across 5,454 turns. It uses dataset revision
`ae834af9e9bddf73d1f550c190aaeb99bf31f523`; its span sets match the existing
benchmark. See the [English comparison](output/livekit__eot-bench-data__validation__min_silence_100ms/en/comparison/report.md)
and [language comparison](output/livekit__eot-bench-data__validation__min_silence_100ms/language_comparison/report.md).

In a Python 3.11 environment, install the pinned model runtime and run English
predictions:

```bash
python -m pip install -e ".[vap]"
eot-harness predict \
  --path livekit/eot-bench-data \
  --name en \
  --split validation \
  --adapter eot_harness.vap_adapter:VAPAdapter \
  --revision ae834af9e9bddf73d1f550c190aaeb99bf31f523 \
  --batch-size 1 \
  --output-dir output
```

The first run downloads the VAP and CPC checkpoints. CUDA is used when
available; otherwise inference runs on the CPU. Use `--name all` to evaluate
all benchmark languages. The code revision and default checkpoint revision
are pinned. Python callers can override `checkpoint_filename`, `revision`,
`max_audio_sec`, or `device` in the adapter constructor.

### p99lab turn-1 and turn-1-mini

Both models are English-only batch adapters with open weights on Hugging Face
(Apache-2.0). Neither sets a fixed `score_point`: metrics sweep the full score
trace. Both low-pass the audio at 4 kHz inside their packages.

`P99LabTurn1MiniAdapter` scores with
[`p99lab/turn-1-mini`](https://huggingface.co/p99lab/turn-1-mini), a
5.3M-parameter audio-only streaming model. It ignores text history. Each causal
prefix (up to 40 seconds) is scored on its own from a zero state, so other items
in the batch do not change its score.

`P99LabTurn1Adapter` scores with
[`p99lab/turn-1`](https://huggingface.co/p99lab/turn-1), which averages two
estimates built on two open speech encoders (Apache-2.0, downloaded from
their own repositories). It uses up to 8 seconds of recent audio
and the last assistant message from `messages`, never the words of the turn
under judgement. It runs in float32; use a CUDA GPU with 20 GB.

Both adapters pin the Hugging Face revision of the weights they load. The
turn-1-mini pin is v1.2.3; later revisions of that repository add a v2.0.0
model that this adapter does not score.

Install the model packages at the same revisions and run English predictions:

```bash
python -m pip install "p99turn[torch] @ https://huggingface.co/p99lab/turn-1-mini/resolve/22bcc75c9857d664ede4811cf3dfaa46be7c4376/dist/p99turn-1.2.3-py3-none-any.whl#sha256=4cb4802e04ae8b013f14499d858024a59ec40cc9d36db8b8c49155d623b7e273"
python -m pip install "p99turn1 @ https://huggingface.co/p99lab/turn-1/resolve/41f0273746c893187e687ef5a3e423830afbdd59/dist/p99turn1-1.0.0-py3-none-any.whl#sha256=d46de9162affb1bc8586675c1935e182184bf97caaec480d0602ba4b315af660"
python -m pip install transformers==4.57.6 accelerate==1.12.0
python -m pip install --no-deps qwen-asr==0.0.6

eot-harness predict \
  --path livekit/eot-bench-data \
  --name en \
  --split validation \
  --revision ae834af9e9bddf73d1f550c190aaeb99bf31f523 \
  --adapter eot_harness.p99lab_turn_adapter:P99LabTurn1MiniAdapter \
  --batch-size 64 \
  --output-dir output

eot-harness predict \
  --path livekit/eot-bench-data \
  --name en \
  --split validation \
  --revision ae834af9e9bddf73d1f550c190aaeb99bf31f523 \
  --adapter eot_harness.p99lab_turn_adapter:P99LabTurn1Adapter \
  --batch-size 64 \
  --output-dir output
```

`qwen-asr` is installed without its dependencies because only its model code is
needed. turn-1-mini runs on a CPU in about 25 minutes. To run without
downloads, pass a local directory as `model_id` in the adapter constructor, and
set `P99TURN1_BACKBONE` and `P99TURN1_BACKBONE_SMALL` to local copies of the two
speech encoders. The Modal `p99lab` preset builds an image with these packages:

```bash
modal run -m eot_harness.modal_runner::run_predict \
  --config-json '{"path":"livekit/eot-bench-data","name":"en","split":"validation","revision":"ae834af9e9bddf73d1f550c190aaeb99bf31f523","adapter":"eot_harness.p99lab_turn_adapter:P99LabTurn1Adapter","batch_size":64,"modal_preset":"p99lab"}'
```

### Inworld SAVA

`InworldSavaAdapter` scores with [`inworld/sava`](https://huggingface.co/inworld/sava),
a 25.5M-parameter audio-only streaming model with open weights (Apache-2.0). It
detects speech and end of turn in one model; see the
[announcement](https://inworld.ai/blog/introducing-sava) and the
[code](https://github.com/inworld-ai/sava). The harness reads only the
end-of-turn probability. The adapter supports all 14 benchmark languages and
ignores text history.

`InworldSavaAdapter` is a streaming adapter. It resamples each turn to 16 kHz
and makes one causal pass over it, which gives one end-of-turn probability for
each whole 40 ms frame. The score at a prediction timestamp is the probability
of the last frame that ends at or before it, so it uses no later audio. The
adapter adds no silence after the audio, and a timestamp before the end of the
first frame scores `0.0`. The model hears the turn from its start. Metrics sweep
the full score trace; the adapter does not set a fixed `score_point`.

The committed validation run covers all 14 languages: 186,166 prediction
points across 7,342 turns, with no skipped turns. It uses dataset revision
`ae834af9e9bddf73d1f550c190aaeb99bf31f523`; its span sets match the existing
benchmark. See the [English comparison](output/livekit__eot-bench-data__validation__min_silence_100ms/en/comparison/report.md)
and [language comparison](output/livekit__eot-bench-data__validation__min_silence_100ms/language_comparison/report.md).

The adapter pins the Hugging Face revision of the weights it loads. Install the
model package and run English predictions:

```bash
python -m pip install inworld-sava==1.0.0

eot-harness predict-streaming \
  --path livekit/eot-bench-data \
  --name en \
  --split validation \
  --revision ae834af9e9bddf73d1f550c190aaeb99bf31f523 \
  --adapter eot_harness.inworld_sava_adapter:InworldSavaAdapter \
  --output-dir output
```

The first run downloads the weights (51 MB). CUDA is used when available;
otherwise inference runs on the CPU. Use `--name all` to evaluate all benchmark
languages. To run without downloads, pass a local weights file as `model_id`
with `revision=None` in the adapter constructor.

### ISSEN-EOT

[ISSEN-EOT](https://huggingface.co/isseninc/issen-eot) v1.3 is a multilingual
turn detector built on Voxtral-Mini-4B-Realtime, with a second audio encoder
from Qwen3-ASR-1.7B (Apache-2.0). All 14 languages use the same weights and
settings. The contextual adapters use up to 15 seconds of 16 kHz mono audio,
the last assistant message, and up to three preceding exchanges. They exclude
the current user's transcript. Each prefix is scored on its own, so padding in
a batch cannot change a score. The model needs about 10 GB of GPU memory.

```bash
python -m pip install -e . transformers==5.27.1 mistral-common==1.13.1
```

#### Streaming evaluation with elapsed silence

`IssenEotStreamingAdapter` uses the benchmark's pause start as the clock.
It scores only audio available at 200, 400, 600, 800 and 1000 ms of a pause.
At each completed step, it returns `sigmoid(logit + 1.5 * (s - 0.2))`, where
`s` is the elapsed silence in seconds. The v1.3 model does not read `s`; only
this fixed adjustment does. It raises confidence as silence continues. The
score starts at zero for each pause and holds between updates and after the last
one. Labels and the remaining pause duration are excluded from inference. The
harness reports the trace on its usual 100 ms grid.

```bash
eot-harness predict-streaming \
  --path livekit/eot-bench-data --name all --split validation \
  --revision ae834af9e9bddf73d1f550c190aaeb99bf31f523 \
  --adapter eot_harness.issen_eot_adapter:IssenEotStreamingAdapter \
  --output-dir output/issen

for pred in output/issen/*/*/*/predictions.parquet; do
  eot-harness compute-metrics --predictions "$pred" --output-dir "$(dirname "$pred")/metrics"
done
```

The equivalent Modal L4 run uses the `issen_eot` preset and requires `HF_TOKEN`.

```bash
modal run -m eot_harness.modal_runner::run_predict --output-dir output/issen \
  --config-json '{"path":"livekit/eot-bench-data","name":"all","split":"validation","revision":"ae834af9e9bddf73d1f550c190aaeb99bf31f523","adapter":"eot_harness.issen_eot_adapter:IssenEotStreamingAdapter","streaming":true,"modal_preset":"issen_eot"}'
```

#### Raw model comparisons

For unadjusted probabilities without a pause clock, use the batch interface.
Replace `IssenEotAdapter` with `IssenEotAudioOnlyAdapter` to exclude all text.

```bash
eot-harness predict \
  --path livekit/eot-bench-data --name all --split validation \
  --revision ae834af9e9bddf73d1f550c190aaeb99bf31f523 \
  --adapter eot_harness.issen_eot_adapter:IssenEotAdapter \
  --batch-size 1 --output-dir output/issen-raw
```

For each run, use `eot-harness compute-metrics` without `--score-point` so the
standard threshold, action-delay and timeout sweep sees the full trace. Keep
the streaming and raw results separate.

### Sprag Turns

`SpragTurnsAdapter` scores with Sprag Turns, a hosted end-of-turn model served
over a WebSocket (`wss://api.sprag.ai/v1/turns`, model `sprag-turns`). The
adapter supports all 14 benchmark languages. The session uses client turn
detection (`turn_detection: null`), so the server runs no voice activity
detection or reading schedule of its own. For each grid point the harness
scores, the adapter streams the turn's 16 kHz PCM16 audio up to that timestamp,
in 100 ms chunks, and sends a `reading.request`; the `probability` in the
matching `reading.result` is the harness's `p_eot` at that point. Every score
therefore reflects exactly the causal audio up to its grid point. A failed
reading or dropped connection retries the turn on a new session. The adapter
sends the last assistant message from `messages` as context. Metrics sweep the full score trace; the adapter does not set a fixed `score_point`.

The committed validation run covers all 14 languages: 186,166 prediction
points across 7,342 turns, with no skipped turns, run against the public
endpoint with 10 concurrent sessions. It uses dataset revision
`ae834af9e9bddf73d1f550c190aaeb99bf31f523`. See the [English comparison](output/livekit__eot-bench-data__validation__min_silence_100ms/en/comparison/report.md)
and [language comparison](output/livekit__eot-bench-data__validation__min_silence_100ms/language_comparison/report.md).

The adapter requires `SPRAG_API_KEY`. Run English predictions:

```bash
eot-harness predict-streaming \
  --path livekit/eot-bench-data \
  --name en \
  --split validation \
  --revision ae834af9e9bddf73d1f550c190aaeb99bf31f523 \
  --adapter eot_harness.sprag_turns_adapter:SpragTurnsAdapter \
  --output-dir output
```

Use `--name all` to evaluate all benchmark languages. Audio is sent as fast as
the readings return, not in real time; the committed run of 7,342 turns took
34 minutes at 10 concurrent sessions.

<details>
<summary><b>Modal Batch Prediction</b></summary>

Run Modal-backed batch prediction jobs with the package-owned entrypoint:

```bash
modal run -m eot_harness.modal_runner::run_predict \
  --config-json '{"path":"livekit/eot-bench-data","name":"all","split":"validation","adapter":"eot_harness.livekit_turn_detector_mini_adapter:LiveKitTurnDetectorMiniAdapter","modal_preset":"audio"}'
```

The Modal runner writes the same `predictions.parquet` and `manifest.json` as
local `predict`, including the same span-set/model-run directory layout under
`--output-dir`, which defaults to `output`. Supported presets are `default`,
`audio`, `ultravad`, `vap`, `p99lab`, and `issen_eot`; choose one with `--preset` or by adding
`"modal_preset": "audio"` to the config JSON.

Run VAP on an L4 GPU with its own dependency image:

```bash
modal run -m eot_harness.modal_runner::run_predict \
  --config-json '{"path":"livekit/eot-bench-data","name":"en","split":"validation","adapter":"eot_harness.vap_adapter:VAPAdapter","batch_size":1,"modal_preset":"vap"}'
```

The Modal runner calls the batch `predict` path by default. For a streaming
adapter, add `"streaming": true` to the config JSON to call `predict-streaming`.

</details>
