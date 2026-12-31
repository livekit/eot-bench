# EoT Model Comparison

## Pareto Frontier

![Pareto frontier](pareto_frontier.png)

## Best Cutoff Rate at Latency Budget

![Best cutoff rate at latency budgets](cutoff_rate_at_latency_budget_300_600ms.png)

| Model | Best cutoff rate @ 0.3s latency | Best cutoff rate @ 0.6s latency |
| --- | --- | --- |
| LiveKit Turn Detector v1.1 | 10.4% | 4.7% |
| ISSEN-EOT (streaming) | **9.5%** | **4.4%** |
| Sprag Turns | 12.8% | 5.9% |
| LiveKit Turn Detector v1.1-mini | 18.2% | 8.2% |
| Soniox | - | 11.4% |
| Cartesia Ink 2 | - | 9.1% |
| Deepgram Flux | 16.4% | 8.7% |
| Gradium | 58.9% | 15.2% |
| Inworld SAVA | 37.2% | 16.0% |
| SmartTurn v3.2 | 38.7% | 17.3% |
| ultraVAD | 41.6% | 17.6% |
| AssemblyAI | 52.5% | 18.3% |
| OpenAI GPT Realtime 2 | - | - |
| VAP (silent agent) | 52.6% | 18.8% |
| VAD baseline | 58.9% | 24.5% |

## Best Latency at Cutoff Budget

![Best latency at cutoff budgets](latency_at_cutoff_budget_5_10pct.png)

| Model | Best mean latency @ 5% cutoff | Best mean latency @ 10% cutoff |
| --- | --- | --- |
| LiveKit Turn Detector v1.1 | **528 ms** | 301 ms |
| ISSEN-EOT (streaming) | 540 ms | **278 ms** |
| Sprag Turns | 640 ms | 384 ms |
| LiveKit Turn Detector v1.1-mini | 722 ms | 502 ms |
| Soniox | 800 ms | 611 ms |
| Cartesia Ink 2 | 808 ms | 545 ms |
| Deepgram Flux | 820 ms | 536 ms |
| Gradium | 934 ms | 709 ms |
| Inworld SAVA | 944 ms | 725 ms |
| SmartTurn v3.2 | 980 ms | 769 ms |
| ultraVAD | 986 ms | 764 ms |
| AssemblyAI | 1031 ms | 792 ms |
| OpenAI GPT Realtime 2 | 1044 ms | 755 ms |
| VAP (silent agent) | 1067 ms | 841 ms |
| VAD baseline | 1200 ms | 1000 ms |

## Operating Points

| Type | Budget | Model | Mean Latency | Cutoff | Detect | Threshold | Action Delay | Timeout |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Cutoff | 5.0% | LiveKit Turn Detector v1.1 | 0.528 | 5.0% | 92.0% | 0.490 | 0.400 | 2.000 |
| Cutoff | 5.0% | ISSEN-EOT (streaming) | 0.539 | 5.0% | 95.0% | 0.880 | 0.400 | 2.500 |
| Cutoff | 5.0% | Sprag Turns | 0.640 | 5.0% | 94.5% | 0.710 | 0.500 | 2.000 |
| Cutoff | 5.0% | LiveKit Turn Detector v1.1-mini | 0.723 | 5.0% | 91.2% | 0.400 | 0.600 | 2.000 |
| Cutoff | 5.0% | Soniox | 0.800 | 5.0% | 75.8% | 0.990 | 0.400 | 2.000 |
| Cutoff | 5.0% | Cartesia Ink 2 | 0.808 | 5.0% | 93.0% | 0.990 | 0.600 | 3.000 |
| Cutoff | 5.0% | Deepgram Flux | 0.820 | 4.8% | 98.5% | 0.660 | 0.800 | 2.000 |
| Cutoff | 5.0% | Gradium | 0.934 | 4.8% | 75.8% | 0.650 | 0.200 | 1.500 |
| Cutoff | 5.0% | Inworld SAVA | 0.944 | 5.0% | 88.0% | 0.710 | 0.800 | 2.000 |
| Cutoff | 5.0% | SmartTurn v3.2 | 0.980 | 5.0% | 85.0% | 0.770 | 0.800 | 2.000 |
| Cutoff | 5.0% | ultraVAD | 0.986 | 5.0% | 84.5% | 0.210 | 0.800 | 2.000 |
| Cutoff | 5.0% | AssemblyAI | 1.031 | 5.0% | 89.2% | 0.300 | 0.900 | 2.000 |
| Cutoff | 5.0% | OpenAI GPT Realtime 2 | 1.044 | 4.8% | 91.2% | 0.990 | 1.000 | 1.500 |
| Cutoff | 5.0% | VAP (silent agent) | 1.067 | 5.0% | 90.2% | 0.070 | 1.000 | 1.500 |
| Cutoff | 10.0% | LiveKit Turn Detector v1.1 | 0.301 | 9.8% | 92.2% | 0.480 | 0.200 | 1.500 |
| Cutoff | 10.0% | ISSEN-EOT (streaming) | 0.278 | 9.8% | 97.8% | 0.790 | 0.200 | 2.000 |
| Cutoff | 10.0% | Sprag Turns | 0.384 | 10.0% | 95.8% | 0.690 | 0.200 | 2.000 |
| Cutoff | 10.0% | LiveKit Turn Detector v1.1-mini | 0.502 | 9.8% | 76.8% | 0.530 | 0.200 | 1.500 |
| Cutoff | 10.0% | Soniox | 0.611 | 7.5% | 75.8% | 0.990 | 0.200 | 1.500 |
| Cutoff | 10.0% | Cartesia Ink 2 | 0.545 | 9.2% | 93.0% | 0.990 | 0.200 | 2.000 |
| Cutoff | 10.0% | Deepgram Flux | 0.536 | 9.8% | 98.5% | 0.700 | 0.500 | 1.500 |
| Cutoff | 10.0% | Gradium | 0.709 | 10.0% | 91.5% | 0.380 | 0.500 | 1.500 |
| Cutoff | 10.0% | Inworld SAVA | 0.725 | 9.7% | 86.2% | 0.750 | 0.600 | 1.500 |
| Cutoff | 10.0% | SmartTurn v3.2 | 0.769 | 9.8% | 81.2% | 0.870 | 0.600 | 1.500 |
| Cutoff | 10.0% | ultraVAD | 0.764 | 10.0% | 81.8% | 0.250 | 0.600 | 1.500 |
| Cutoff | 10.0% | AssemblyAI | 0.792 | 9.8% | 91.5% | 0.030 | 0.700 | 1.500 |
| Cutoff | 10.0% | OpenAI GPT Realtime 2 | 0.755 | 10.0% | 91.2% | 0.990 | 0.600 | 2.000 |
| Cutoff | 10.0% | VAP (silent agent) | 0.841 | 9.5% | 90.2% | 0.070 | 0.700 | 1.500 |
| Latency | 300ms | LiveKit Turn Detector v1.1 | 0.298 | 10.4% | 92.5% | 0.450 | 0.200 | 1.500 |
| Latency | 300ms | ISSEN-EOT (streaming) | 0.292 | 9.5% | 97.8% | 0.800 | 0.200 | 2.500 |
| Latency | 300ms | Sprag Turns | 0.299 | 12.8% | 98.0% | 0.600 | 0.200 | 2.500 |
| Latency | 300ms | LiveKit Turn Detector v1.1-mini | 0.294 | 18.2% | 92.8% | 0.380 | 0.200 | 1.500 |
| Latency | 300ms | Soniox | - | - | - | - | - | - |
| Latency | 300ms | Cartesia Ink 2 | - | - | - | - | - | - |
| Latency | 300ms | Deepgram Flux | 0.300 | 16.4% | 98.5% | 0.610 | 0.200 | 2.000 |
| Latency | 300ms | Gradium | 0.300 | 58.9% | 100.0% | 0.000 | 0.300 | 1.000 |
| Latency | 300ms | Inworld SAVA | 0.296 | 37.2% | 88.8% | 0.700 | 0.200 | 1.000 |
| Latency | 300ms | SmartTurn v3.2 | 0.298 | 38.7% | 87.8% | 0.650 | 0.200 | 1.000 |
| Latency | 300ms | ultraVAD | 0.296 | 41.6% | 88.0% | 0.170 | 0.200 | 1.000 |
| Latency | 300ms | AssemblyAI | 0.294 | 52.5% | 97.0% | 0.000 | 0.200 | 1.000 |
| Latency | 300ms | OpenAI GPT Realtime 2 | - | - | - | - | - | - |
| Latency | 300ms | VAP (silent agent) | 0.262 | 52.6% | 99.2% | 0.020 | 0.200 | 1.500 |
| Latency | 600ms | LiveKit Turn Detector v1.1 | 0.580 | 4.7% | 88.8% | 0.540 | 0.400 | 2.000 |
| Latency | 600ms | ISSEN-EOT (streaming) | 0.595 | 4.4% | 91.5% | 0.920 | 0.400 | 2.000 |
| Latency | 600ms | Sprag Turns | 0.599 | 5.9% | 92.8% | 0.730 | 0.400 | 2.000 |
| Latency | 600ms | LiveKit Turn Detector v1.1-mini | 0.592 | 8.2% | 88.0% | 0.440 | 0.400 | 2.000 |
| Latency | 600ms | Soniox | 0.557 | 11.4% | 75.8% | 0.990 | 0.400 | 1.000 |
| Latency | 600ms | Cartesia Ink 2 | 0.567 | 9.1% | 93.0% | 0.990 | 0.300 | 2.000 |
| Latency | 600ms | Deepgram Flux | 0.543 | 8.7% | 98.5% | 0.700 | 0.500 | 2.000 |
| Latency | 600ms | Gradium | 0.599 | 15.2% | 93.8% | 0.250 | 0.400 | 1.000 |
| Latency | 600ms | Inworld SAVA | 0.592 | 16.0% | 83.0% | 0.790 | 0.400 | 1.500 |
| Latency | 600ms | SmartTurn v3.2 | 0.594 | 17.3% | 81.2% | 0.870 | 0.500 | 1.000 |
| Latency | 600ms | ultraVAD | 0.592 | 17.6% | 58.2% | 0.460 | 0.300 | 1.000 |
| Latency | 600ms | AssemblyAI | 0.598 | 18.3% | 88.0% | 0.100 | 0.500 | 1.000 |
| Latency | 600ms | OpenAI GPT Realtime 2 | - | - | - | - | - | - |
| Latency | 600ms | VAP (silent agent) | 0.599 | 18.8% | 90.2% | 0.070 | 0.200 | 1.500 |
