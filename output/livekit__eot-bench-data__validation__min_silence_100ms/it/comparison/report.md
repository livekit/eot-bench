# EoT Model Comparison

## Pareto Frontier

![Pareto frontier](pareto_frontier.png)

## Best Cutoff Rate at Latency Budget

![Best cutoff rate at latency budgets](cutoff_rate_at_latency_budget_300_600ms.png)

| Model | Best cutoff rate @ 0.3s latency | Best cutoff rate @ 0.6s latency |
| --- | --- | --- |
| ISSEN-EOT (streaming) | **14.1%** | **5.1%** |
| Sprag Turns | 15.9% | 5.3% |
| LiveKit Turn Detector v1.1 | 14.3% | 6.0% |
| Soniox | - | 7.6% |
| LiveKit Turn Detector v1.1-mini | 27.3% | 10.2% |
| Gradium | 55.0% | 14.3% |
| SmartTurn v3.2 | 44.1% | 15.2% |
| AssemblyAI | - | 13.9% |
| ultraVAD | 40.4% | 15.5% |
| OpenAI GPT Realtime 2 | - | - |
| Inworld SAVA | 36.3% | 14.1% |
| VAP (silent agent) | 50.3% | 15.5% |
| Deepgram Flux | 27.3% | 12.2% |
| VAD baseline | 55.0% | 20.6% |

## Best Latency at Cutoff Budget

![Best latency at cutoff budgets](latency_at_cutoff_budget_5_10pct.png)

| Model | Best mean latency @ 5% cutoff | Best mean latency @ 10% cutoff |
| --- | --- | --- |
| ISSEN-EOT (streaming) | **612 ms** | **391 ms** |
| Sprag Turns | 624 ms | 409 ms |
| LiveKit Turn Detector v1.1 | 648 ms | 408 ms |
| Soniox | 851 ms | 473 ms |
| LiveKit Turn Detector v1.1-mini | 908 ms | 622 ms |
| Gradium | 935 ms | 696 ms |
| SmartTurn v3.2 | 980 ms | 746 ms |
| AssemblyAI | 994 ms | 717 ms |
| ultraVAD | 1005 ms | 729 ms |
| OpenAI GPT Realtime 2 | 1009 ms | 751 ms |
| Inworld SAVA | 1010 ms | 754 ms |
| VAP (silent agent) | 1012 ms | 718 ms |
| Deepgram Flux | 1022 ms | 672 ms |
| VAD baseline | 1100 ms | 900 ms |

## Operating Points

| Type | Budget | Model | Mean Latency | Cutoff | Detect | Threshold | Action Delay | Timeout |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Cutoff | 5.0% | ISSEN-EOT (streaming) | 0.613 | 4.6% | 86.0% | 0.840 | 0.300 | 2.000 |
| Cutoff | 5.0% | Sprag Turns | 0.624 | 4.6% | 88.5% | 0.740 | 0.300 | 2.000 |
| Cutoff | 5.0% | LiveKit Turn Detector v1.1 | 0.648 | 4.8% | 71.0% | 0.890 | 0.300 | 1.500 |
| Cutoff | 5.0% | Soniox | 0.851 | 4.2% | 77.0% | 0.990 | 0.500 | 2.000 |
| Cutoff | 5.0% | LiveKit Turn Detector v1.1-mini | 0.908 | 4.8% | 84.0% | 0.330 | 0.700 | 2.000 |
| Cutoff | 5.0% | Gradium | 0.935 | 4.8% | 76.0% | 0.510 | 0.600 | 1.500 |
| Cutoff | 5.0% | SmartTurn v3.2 | 0.980 | 4.8% | 92.8% | 0.050 | 0.900 | 2.000 |
| Cutoff | 5.0% | AssemblyAI | 0.994 | 4.8% | 91.8% | 0.020 | 0.900 | 2.000 |
| Cutoff | 5.0% | ultraVAD | 1.005 | 4.8% | 99.5% | 0.010 | 1.000 | 2.000 |
| Cutoff | 5.0% | OpenAI GPT Realtime 2 | 1.009 | 4.4% | 90.8% | 0.990 | 0.900 | 2.000 |
| Cutoff | 5.0% | Inworld SAVA | 1.010 | 4.6% | 99.0% | 0.320 | 1.000 | 2.000 |
| Cutoff | 5.0% | VAP (silent agent) | 1.012 | 4.4% | 76.2% | 0.100 | 0.800 | 1.500 |
| Cutoff | 5.0% | Deepgram Flux | 1.022 | 4.8% | 95.8% | 0.520 | 1.000 | 1.500 |
| Cutoff | 10.0% | ISSEN-EOT (streaming) | 0.391 | 9.9% | 88.2% | 0.820 | 0.200 | 1.000 |
| Cutoff | 10.0% | Sprag Turns | 0.409 | 9.7% | 92.5% | 0.680 | 0.200 | 1.500 |
| Cutoff | 10.0% | LiveKit Turn Detector v1.1 | 0.408 | 9.9% | 74.0% | 0.860 | 0.200 | 1.000 |
| Cutoff | 10.0% | Soniox | 0.473 | 9.5% | 76.5% | 0.990 | 0.200 | 1.000 |
| Cutoff | 10.0% | LiveKit Turn Detector v1.1-mini | 0.622 | 9.9% | 63.0% | 0.510 | 0.400 | 1.000 |
| Cutoff | 10.0% | Gradium | 0.696 | 9.9% | 83.8% | 0.370 | 0.500 | 1.000 |
| Cutoff | 10.0% | SmartTurn v3.2 | 0.746 | 9.7% | 84.5% | 0.260 | 0.700 | 1.000 |
| Cutoff | 10.0% | AssemblyAI | 0.717 | 9.9% | 74.2% | 0.650 | 0.600 | 1.000 |
| Cutoff | 10.0% | ultraVAD | 0.729 | 9.7% | 54.2% | 0.430 | 0.500 | 1.000 |
| Cutoff | 10.0% | OpenAI GPT Realtime 2 | 0.751 | 9.7% | 90.8% | 0.990 | 0.600 | 1.500 |
| Cutoff | 10.0% | Inworld SAVA | 0.754 | 9.9% | 82.0% | 0.710 | 0.700 | 1.000 |
| Cutoff | 10.0% | VAP (silent agent) | 0.718 | 9.7% | 73.8% | 0.090 | 0.500 | 1.000 |
| Cutoff | 10.0% | Deepgram Flux | 0.672 | 9.9% | 94.5% | 0.640 | 0.600 | 1.500 |
| Latency | 300ms | ISSEN-EOT (streaming) | 0.299 | 14.1% | 95.0% | 0.620 | 0.200 | 1.500 |
| Latency | 300ms | Sprag Turns | 0.293 | 15.9% | 93.0% | 0.580 | 0.200 | 1.000 |
| Latency | 300ms | LiveKit Turn Detector v1.1 | 0.296 | 14.3% | 88.0% | 0.620 | 0.200 | 1.000 |
| Latency | 300ms | Soniox | - | - | - | - | - | - |
| Latency | 300ms | LiveKit Turn Detector v1.1-mini | 0.298 | 27.3% | 87.8% | 0.280 | 0.200 | 1.000 |
| Latency | 300ms | Gradium | 0.300 | 55.0% | 100.0% | 0.000 | 0.300 | 1.000 |
| Latency | 300ms | SmartTurn v3.2 | 0.298 | 44.1% | 87.8% | 0.140 | 0.200 | 1.000 |
| Latency | 300ms | AssemblyAI | - | - | - | - | - | - |
| Latency | 300ms | ultraVAD | 0.300 | 40.4% | 87.5% | 0.170 | 0.200 | 1.000 |
| Latency | 300ms | OpenAI GPT Realtime 2 | - | - | - | - | - | - |
| Latency | 300ms | Inworld SAVA | 0.299 | 36.3% | 88.8% | 0.630 | 0.200 | 1.000 |
| Latency | 300ms | VAP (silent agent) | 0.260 | 50.3% | 99.0% | 0.020 | 0.200 | 1.000 |
| Latency | 300ms | Deepgram Flux | 0.299 | 27.3% | 96.0% | 0.470 | 0.200 | 1.000 |
| Latency | 600ms | ISSEN-EOT (streaming) | 0.599 | 5.1% | 84.8% | 0.860 | 0.200 | 2.000 |
| Latency | 600ms | Sprag Turns | 0.588 | 5.3% | 89.8% | 0.720 | 0.300 | 2.000 |
| Latency | 600ms | LiveKit Turn Detector v1.1 | 0.593 | 6.0% | 82.8% | 0.760 | 0.300 | 2.000 |
| Latency | 600ms | Soniox | 0.589 | 7.6% | 76.8% | 0.990 | 0.200 | 1.500 |
| Latency | 600ms | LiveKit Turn Detector v1.1-mini | 0.598 | 10.2% | 57.5% | 0.550 | 0.300 | 1.000 |
| Latency | 600ms | Gradium | 0.600 | 14.3% | 95.2% | 0.170 | 0.500 | 1.500 |
| Latency | 600ms | SmartTurn v3.2 | 0.598 | 15.2% | 67.0% | 0.890 | 0.400 | 1.000 |
| Latency | 600ms | AssemblyAI | 0.597 | 13.9% | 86.2% | 0.220 | 0.500 | 1.000 |
| Latency | 600ms | ultraVAD | 0.594 | 15.5% | 81.2% | 0.220 | 0.500 | 1.000 |
| Latency | 600ms | OpenAI GPT Realtime 2 | - | - | - | - | - | - |
| Latency | 600ms | Inworld SAVA | 0.598 | 14.1% | 80.5% | 0.750 | 0.500 | 1.000 |
| Latency | 600ms | VAP (silent agent) | 0.595 | 15.5% | 89.5% | 0.050 | 0.500 | 1.000 |
| Latency | 600ms | Deepgram Flux | 0.593 | 12.2% | 94.5% | 0.640 | 0.500 | 1.500 |
