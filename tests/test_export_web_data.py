from __future__ import annotations

import importlib.util
from pathlib import Path

import pandas as pd

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "export_web_data.py"
# The tolerance that site/src/turn-detector/selection.ts uses in its budget checks.
SITE_EPSILON = 1e-9


def _load_script():
    spec = importlib.util.spec_from_file_location("export_web_data", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_frontier_does_not_round_over_budget_points_into_the_budget(tmp_path):
    path = tmp_path / "tradeoff.parquet"
    pd.DataFrame(
        {
            "mean_latency": [0.3004, 0.788, 0.810],
            "cutoff_rate": [0.134, 0.05004, 0.0498],
            "is_pareto": [True, True, True],
        }
    ).to_parquet(path)

    frontier = _load_script().read_frontier(str(path), max_points=100)

    assert min(lat for lat, cut in frontier if cut <= 0.05 + SITE_EPSILON) == 0.810
    assert not [cut for lat, cut in frontier if lat <= 0.3 + SITE_EPSILON]
