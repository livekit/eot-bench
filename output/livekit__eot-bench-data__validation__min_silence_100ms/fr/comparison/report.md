# EoT Model Comparison

## Pareto Frontier

![Pareto frontier](pareto_frontier.png)

## Best Cutoff Rate at Latency Budget

![Best cutoff rate at latency budgets](cutoff_rate_at_latency_budget_300_600ms.png)

| Model | Best cutoff rate @ 0.3s latency | Best cutoff rate @ 0.6s latency |
| --- | --- | --- |
| ISSEN-EOT (streaming) | **7.3%** | **3.0%** |
| Sprag Turns | 9.0% | 3.4% |
| Cartesia Ink 2 | - | 4.3% |
| Soniox | - | 3.9% |
| LiveKit Turn Detector v1.1 | 10.2% | 4.7% |
| LiveKit Turn Detector v1.1-mini | 15.2% | 5.7% |
| Deepgram Flux | 13.1% | 5.7% |
| Gradium | 56.6% | 8.2% |
| Inworld SAVA | 31.7% | 9.1% |
| AssemblyAI | 41.8% | 9.7% |
| OpenAI GPT Realtime 2 | - | - |
| ultraVAD | 34.4% | 10.8% |
| SmartTurn v3.2 | 38.9% | 10.6% |
| VAP (silent agent) | 54.5% | 16.7% |
| VAD baseline | 56.6% | 18.5% |

## Best Latency at Cutoff Budget

![Best latency at cutoff budgets](latency_at_cutoff_budget_5_10pct.png)

| Model | Best mean latency @ 5% cutoff | Best mean latency @ 10% cutoff |
| --- | --- | --- |
| ISSEN-EOT (streaming) | **409 ms** | **256 ms** |
| Sprag Turns | 483 ms | 285 ms |
| Cartesia Ink 2 | 538 ms | 471 ms |
| Soniox | 557 ms | 463 ms |
| LiveKit Turn Detector v1.1 | 587 ms | 314 ms |
| LiveKit Turn Detector v1.1-mini | 654 ms | 418 ms |
| Deepgram Flux | 676 ms | 353 ms |
| Gradium | 750 ms | 563 ms |
| Inworld SAVA | 814 ms | 568 ms |
| AssemblyAI | 822 ms | 598 ms |
| OpenAI GPT Realtime 2 | 837 ms | 652 ms |
| ultraVAD | 846 ms | 613 ms |
| SmartTurn v3.2 | 873 ms | 608 ms |
| VAP (silent agent) | 917 ms | 715 ms |
| VAD baseline | 1000 ms | 800 ms |

## Operating Points

| Type | Budget | Model | Mean Latency | Cutoff | Detect | Threshold | Action Delay | Timeout |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Cutoff | 5.0% | ISSEN-EOT (streaming) | 0.409 | 4.8% | 91.8% | 0.820 | 0.200 | 1.500 |
| Cutoff | 5.0% | Sprag Turns | 0.483 | 4.8% | 93.2% | 0.570 | 0.300 | 1.500 |
| Cutoff | 5.0% | Cartesia Ink 2 | 0.538 | 4.8% | 95.5% | 0.990 | 0.300 | 2.000 |
| Cutoff | 5.0% | Soniox | 0.557 | 4.1% | 81.2% | 0.990 | 0.200 | 1.500 |
| Cutoff | 5.0% | LiveKit Turn Detector v1.1 | 0.587 | 4.8% | 83.0% | 0.640 | 0.400 | 1.500 |
| Cutoff | 5.0% | LiveKit Turn Detector v1.1-mini | 0.654 | 4.8% | 70.5% | 0.450 | 0.300 | 1.500 |
| Cutoff | 5.0% | Deepgram Flux | 0.676 | 4.8% | 78.0% | 0.730 | 0.400 | 1.500 |
| Cutoff | 5.0% | Gradium | 0.750 | 4.8% | 94.5% | 0.370 | 0.600 | 1.500 |
| Cutoff | 5.0% | Inworld SAVA | 0.814 | 4.7% | 85.8% | 0.760 | 0.700 | 1.500 |
| Cutoff | 5.0% | AssemblyAI | 0.822 | 4.8% | 87.2% | 0.630 | 0.700 | 1.500 |
| Cutoff | 5.0% | OpenAI GPT Realtime 2 | 0.837 | 3.9% | 95.5% | 0.990 | 0.800 | 1.500 |
| Cutoff | 5.0% | ultraVAD | 0.846 | 4.8% | 51.2% | 0.450 | 0.700 | 1.000 |
| Cutoff | 5.0% | SmartTurn v3.2 | 0.873 | 4.8% | 63.5% | 0.870 | 0.800 | 1.000 |
| Cutoff | 5.0% | VAP (silent agent) | 0.917 | 4.7% | 47.2% | 0.130 | 0.800 | 1.000 |
| Cutoff | 10.0% | ISSEN-EOT (streaming) | 0.256 | 9.5% | 97.5% | 0.540 | 0.200 | 1.500 |
| Cutoff | 10.0% | Sprag Turns | 0.285 | 9.9% | 97.5% | 0.410 | 0.200 | 1.500 |
| Cutoff | 10.0% | Cartesia Ink 2 | 0.471 | 7.3% | 93.2% | 0.990 | 0.200 | 1.000 |
| Cutoff | 10.0% | Soniox | 0.463 | 6.5% | 80.8% | 0.990 | 0.200 | 1.000 |
| Cutoff | 10.0% | LiveKit Turn Detector v1.1 | 0.314 | 9.9% | 91.2% | 0.460 | 0.200 | 1.500 |
| Cutoff | 10.0% | LiveKit Turn Detector v1.1-mini | 0.418 | 9.5% | 72.8% | 0.420 | 0.200 | 1.000 |
| Cutoff | 10.0% | Deepgram Flux | 0.353 | 9.9% | 97.2% | 0.700 | 0.200 | 1.500 |
| Cutoff | 10.0% | Gradium | 0.563 | 9.9% | 98.5% | 0.180 | 0.400 | 1.500 |
| Cutoff | 10.0% | Inworld SAVA | 0.568 | 9.9% | 62.5% | 0.890 | 0.300 | 1.000 |
| Cutoff | 10.0% | AssemblyAI | 0.598 | 9.9% | 77.0% | 0.740 | 0.400 | 1.000 |
| Cutoff | 10.0% | OpenAI GPT Realtime 2 | 0.652 | 9.1% | 95.5% | 0.990 | 0.200 | 1.500 |
| Cutoff | 10.0% | ultraVAD | 0.613 | 9.9% | 55.2% | 0.430 | 0.300 | 1.000 |
| Cutoff | 10.0% | SmartTurn v3.2 | 0.608 | 9.9% | 49.0% | 0.960 | 0.200 | 1.000 |
| Cutoff | 10.0% | VAP (silent agent) | 0.715 | 9.3% | 84.0% | 0.060 | 0.600 | 1.000 |
| Latency | 300ms | ISSEN-EOT (streaming) | 0.300 | 7.3% | 96.8% | 0.640 | 0.200 | 2.000 |
| Latency | 300ms | Sprag Turns | 0.299 | 9.0% | 96.8% | 0.440 | 0.200 | 1.500 |
| Latency | 300ms | Cartesia Ink 2 | - | - | - | - | - | - |
| Latency | 300ms | Soniox | - | - | - | - | - | - |
| Latency | 300ms | LiveKit Turn Detector v1.1 | 0.298 | 10.2% | 92.5% | 0.440 | 0.200 | 1.500 |
| Latency | 300ms | LiveKit Turn Detector v1.1-mini | 0.294 | 15.2% | 88.2% | 0.270 | 0.200 | 1.000 |
| Latency | 300ms | Deepgram Flux | 0.299 | 13.1% | 98.5% | 0.560 | 0.200 | 2.000 |
| Latency | 300ms | Gradium | 0.300 | 56.6% | 100.0% | 0.000 | 0.300 | 1.000 |
| Latency | 300ms | Inworld SAVA | 0.299 | 31.7% | 88.0% | 0.720 | 0.200 | 1.000 |
| Latency | 300ms | AssemblyAI | 0.297 | 41.8% | 98.0% | 0.000 | 0.200 | 1.000 |
| Latency | 300ms | OpenAI GPT Realtime 2 | - | - | - | - | - | - |
| Latency | 300ms | ultraVAD | 0.298 | 34.4% | 87.8% | 0.160 | 0.200 | 1.000 |
| Latency | 300ms | SmartTurn v3.2 | 0.298 | 38.9% | 87.8% | 0.060 | 0.200 | 1.000 |
| Latency | 300ms | VAP (silent agent) | 0.289 | 54.5% | 100.0% | 0.020 | 0.200 | 1.500 |
| Latency | 600ms | ISSEN-EOT (streaming) | 0.573 | 3.0% | 89.8% | 0.850 | 0.400 | 1.500 |
| Latency | 600ms | Sprag Turns | 0.567 | 3.4% | 91.0% | 0.640 | 0.300 | 1.500 |
| Latency | 600ms | Cartesia Ink 2 | 0.576 | 4.3% | 95.5% | 0.990 | 0.400 | 2.000 |
| Latency | 600ms | Soniox | 0.576 | 3.9% | 81.2% | 0.990 | 0.300 | 1.500 |
| Latency | 600ms | LiveKit Turn Detector v1.1 | 0.593 | 4.7% | 82.5% | 0.650 | 0.400 | 1.500 |
| Latency | 600ms | LiveKit Turn Detector v1.1-mini | 0.584 | 5.7% | 70.5% | 0.450 | 0.200 | 1.500 |
| Latency | 600ms | Deepgram Flux | 0.570 | 5.7% | 97.2% | 0.690 | 0.500 | 2.000 |
| Latency | 600ms | Gradium | 0.592 | 8.2% | 98.5% | 0.200 | 0.500 | 1.500 |
| Latency | 600ms | Inworld SAVA | 0.593 | 9.1% | 58.8% | 0.900 | 0.300 | 1.000 |
| Latency | 600ms | AssemblyAI | 0.598 | 9.7% | 77.0% | 0.750 | 0.400 | 1.000 |
| Latency | 600ms | OpenAI GPT Realtime 2 | - | - | - | - | - | - |
| Latency | 600ms | ultraVAD | 0.597 | 10.8% | 67.2% | 0.330 | 0.400 | 1.000 |
| Latency | 600ms | SmartTurn v3.2 | 0.596 | 10.6% | 57.8% | 0.920 | 0.300 | 1.000 |
| Latency | 600ms | VAP (silent agent) | 0.592 | 16.7% | 92.0% | 0.040 | 0.500 | 1.000 |
