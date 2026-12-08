# EoT Model Comparison

## Pareto Frontier

![Pareto frontier](pareto_frontier.png)

## Best Cutoff Rate at Latency Budget

![Best cutoff rate at latency budgets](cutoff_rate_at_latency_budget_300_600ms.png)

| Model | Best cutoff rate @ 0.3s latency | Best cutoff rate @ 0.6s latency |
| --- | --- | --- |
| ISSEN-EOT (streaming) | 20.6% | **6.2%** |
| Sprag Turns | 20.7% | 7.6% |
| LiveKit Turn Detector v1.1 | **17.1%** | 6.9% |
| LiveKit Turn Detector v1.1-mini | 26.0% | 10.5% |
| Soniox | - | 8.7% |
| ultraVAD | 38.8% | 12.8% |
| OpenAI GPT Realtime 2 | - | - |
| VAP (silent agent) | 51.2% | 13.5% |
| SmartTurn v3.2 | 42.9% | 13.2% |
| Inworld SAVA | 49.7% | 16.0% |
| Gradium | 51.2% | 15.5% |
| VAD baseline | 51.2% | 16.3% |

## Best Latency at Cutoff Budget

![Best latency at cutoff budgets](latency_at_cutoff_budget_5_10pct.png)

| Model | Best mean latency @ 5% cutoff | Best mean latency @ 10% cutoff |
| --- | --- | --- |
| ISSEN-EOT (streaming) | **673 ms** | 486 ms |
| Sprag Turns | 741 ms | 503 ms |
| LiveKit Turn Detector v1.1 | 741 ms | **481 ms** |
| LiveKit Turn Detector v1.1-mini | 835 ms | 620 ms |
| Soniox | 886 ms | 548 ms |
| ultraVAD | 926 ms | 688 ms |
| OpenAI GPT Realtime 2 | 941 ms | 666 ms |
| VAP (silent agent) | 941 ms | 689 ms |
| SmartTurn v3.2 | 959 ms | 679 ms |
| Inworld SAVA | 1001 ms | 733 ms |
| Gradium | 1012 ms | 748 ms |
| VAD baseline | 1100 ms | 800 ms |

## Operating Points

| Type | Budget | Model | Mean Latency | Cutoff | Detect | Threshold | Action Delay | Timeout |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Cutoff | 5.0% | ISSEN-EOT (streaming) | 0.673 | 4.8% | 82.0% | 0.850 | 0.400 | 1.500 |
| Cutoff | 5.0% | Sprag Turns | 0.741 | 4.9% | 87.5% | 0.780 | 0.500 | 1.500 |
| Cutoff | 5.0% | LiveKit Turn Detector v1.1 | 0.741 | 4.8% | 84.3% | 0.460 | 0.600 | 1.500 |
| Cutoff | 5.0% | LiveKit Turn Detector v1.1-mini | 0.835 | 4.9% | 83.1% | 0.370 | 0.700 | 1.500 |
| Cutoff | 5.0% | Soniox | 0.886 | 4.9% | 79.4% | 0.990 | 0.700 | 1.500 |
| Cutoff | 5.0% | ultraVAD | 0.926 | 4.9% | 82.0% | 0.270 | 0.800 | 1.500 |
| Cutoff | 5.0% | OpenAI GPT Realtime 2 | 0.941 | 4.9% | 93.9% | 0.990 | 0.900 | 1.500 |
| Cutoff | 5.0% | VAP (silent agent) | 0.941 | 4.9% | 78.5% | 0.110 | 0.600 | 1.500 |
| Cutoff | 5.0% | SmartTurn v3.2 | 0.959 | 4.9% | 77.3% | 0.560 | 0.800 | 1.500 |
| Cutoff | 5.0% | Inworld SAVA | 1.001 | 4.9% | 99.7% | 0.180 | 1.000 | 1.500 |
| Cutoff | 5.0% | Gradium | 1.012 | 4.9% | 97.7% | 0.070 | 1.000 | 1.500 |
| Cutoff | 10.0% | ISSEN-EOT (streaming) | 0.486 | 9.9% | 85.8% | 0.800 | 0.300 | 1.000 |
| Cutoff | 10.0% | Sprag Turns | 0.503 | 9.7% | 84.3% | 0.750 | 0.300 | 1.000 |
| Cutoff | 10.0% | LiveKit Turn Detector v1.1 | 0.481 | 9.9% | 84.9% | 0.450 | 0.300 | 1.500 |
| Cutoff | 10.0% | LiveKit Turn Detector v1.1-mini | 0.620 | 9.7% | 63.4% | 0.480 | 0.400 | 1.000 |
| Cutoff | 10.0% | Soniox | 0.548 | 8.7% | 77.0% | 0.990 | 0.200 | 1.000 |
| Cutoff | 10.0% | ultraVAD | 0.688 | 9.9% | 77.9% | 0.300 | 0.600 | 1.000 |
| Cutoff | 10.0% | OpenAI GPT Realtime 2 | 0.666 | 9.7% | 93.3% | 0.990 | 0.200 | 1.000 |
| Cutoff | 10.0% | VAP (silent agent) | 0.689 | 9.7% | 89.5% | 0.060 | 0.600 | 1.000 |
| Cutoff | 10.0% | SmartTurn v3.2 | 0.679 | 9.9% | 80.2% | 0.400 | 0.600 | 1.000 |
| Cutoff | 10.0% | Inworld SAVA | 0.733 | 9.7% | 95.9% | 0.310 | 0.700 | 1.500 |
| Cutoff | 10.0% | Gradium | 0.748 | 9.7% | 82.6% | 0.250 | 0.600 | 1.000 |
| Latency | 300ms | ISSEN-EOT (streaming) | 0.300 | 20.6% | 96.5% | 0.560 | 0.200 | 1.000 |
| Latency | 300ms | Sprag Turns | 0.297 | 20.7% | 99.4% | 0.610 | 0.200 | 2.000 |
| Latency | 300ms | LiveKit Turn Detector v1.1 | 0.300 | 17.1% | 87.5% | 0.380 | 0.200 | 1.000 |
| Latency | 300ms | LiveKit Turn Detector v1.1-mini | 0.298 | 26.0% | 87.8% | 0.320 | 0.200 | 1.000 |
| Latency | 300ms | Soniox | - | - | - | - | - | - |
| Latency | 300ms | ultraVAD | 0.300 | 38.8% | 87.5% | 0.210 | 0.200 | 1.000 |
| Latency | 300ms | OpenAI GPT Realtime 2 | - | - | - | - | - | - |
| Latency | 300ms | VAP (silent agent) | 0.300 | 51.2% | 100.0% | 0.000 | 0.300 | 1.000 |
| Latency | 300ms | SmartTurn v3.2 | 0.298 | 42.9% | 87.8% | 0.140 | 0.200 | 1.000 |
| Latency | 300ms | Inworld SAVA | 0.300 | 49.7% | 100.0% | 0.080 | 0.300 | 1.000 |
| Latency | 300ms | Gradium | 0.300 | 51.2% | 100.0% | 0.000 | 0.300 | 1.000 |
| Latency | 600ms | ISSEN-EOT (streaming) | 0.599 | 6.2% | 83.1% | 0.830 | 0.300 | 1.500 |
| Latency | 600ms | Sprag Turns | 0.600 | 7.6% | 94.5% | 0.720 | 0.400 | 2.000 |
| Latency | 600ms | LiveKit Turn Detector v1.1 | 0.585 | 6.9% | 83.1% | 0.480 | 0.400 | 1.500 |
| Latency | 600ms | LiveKit Turn Detector v1.1-mini | 0.591 | 10.5% | 51.2% | 0.530 | 0.200 | 1.000 |
| Latency | 600ms | Soniox | 0.548 | 8.7% | 77.0% | 0.990 | 0.200 | 1.000 |
| Latency | 600ms | ultraVAD | 0.594 | 12.8% | 81.1% | 0.280 | 0.500 | 1.000 |
| Latency | 600ms | OpenAI GPT Realtime 2 | - | - | - | - | - | - |
| Latency | 600ms | VAP (silent agent) | 0.596 | 13.5% | 91.9% | 0.050 | 0.500 | 1.000 |
| Latency | 600ms | SmartTurn v3.2 | 0.599 | 13.2% | 80.2% | 0.400 | 0.500 | 1.000 |
| Latency | 600ms | Inworld SAVA | 0.597 | 16.0% | 81.1% | 0.580 | 0.500 | 1.000 |
| Latency | 600ms | Gradium | 0.597 | 15.5% | 94.8% | 0.130 | 0.500 | 1.000 |
