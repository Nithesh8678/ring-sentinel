#!/usr/bin/env python3
"""
THE evaluation harness.

Rules (see CLAUDE.md RULE 3):
  - Keep this file short, boring and hand-verifiable.
  - Do NOT import from src.model. This file loads a scores file, nothing more.
  - Do NOT add abstractions, plugins or a registry here.
  - Every number that appears anywhere in the project comes out of this file.

Usage:
    python scripts/evaluate.py --scores artifacts/test_scores.parquet
    python scripts/evaluate.py --dummy          # random scores, to prove the harness works

Input contract — the scores file must have exactly these columns:
    order_id, order_ts, order_value_inr, p_abuse, y_true
"""

from __future__ import annotations

import argparse
import json
import subprocess
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"

REQUIRED_COLUMNS = ["order_id", "order_ts", "order_value_inr", "p_abuse", "y_true"]

# Filled in by P2.2 - P2.4. Each returns a plain dict; no shared state.
# ---------------------------------------------------------------------------


def ranking_metrics(y_true, p) -> dict:
    """PR-AUC and ROC-AUC. TODO P2.2."""
    raise NotImplementedError("P2.2")


def threshold_metrics(y_true, p, threshold: float) -> dict:
    """Precision, recall, and the full confusion matrix at `threshold`. TODO P2.2."""
    raise NotImplementedError("P2.2")


def calibration_metrics(y_true, p, n_bins: int = 10) -> dict:
    """Brier score, ECE, and reliability-diagram bins. TODO P2.3."""
    raise NotImplementedError("P2.3")


def budget_metrics(df, capacity_per_day: int) -> dict:
    """
    Precision and recall when only `capacity_per_day` cases can be reviewed each day.
    Cases are ranked by expected-cost GAP, not by p_abuse — see SPEC 3.1. TODO P2.4.
    """
    raise NotImplementedError("P2.4")


def money_metrics(df, costs: dict) -> dict:
    """
    Net rupees saved against three mandatory baselines:
      - do_nothing
      - block everything above 0.5
      - rules: return_rate > 0.5 AND payment_method == 'COD'
    Must also report false-positive count and false-positive cost in rupees. TODO P2.4.
    """
    raise NotImplementedError("P2.4")


def ring_metrics() -> dict:
    """Member precision/recall vs rings_truth, plus address-cluster accuracy. TODO P4.6."""
    raise NotImplementedError("P4.6")


# ---------------------------------------------------------------------------


def git_sha() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True
        ).strip()
    except Exception:
        return "unknown"


def validate(df) -> None:
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"scores file missing required columns: {missing}")
    if df["p_abuse"].min() < 0 or df["p_abuse"].max() > 1:
        raise ValueError("p_abuse must lie in [0, 1] — is the model outputting raw margins?")
    if not set(df["y_true"].unique()) <= {0, 1}:
        raise ValueError("y_true must be 0/1")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scores", type=Path, default=ROOT / "artifacts/test_scores.parquet")
    ap.add_argument("--threshold", type=float, default=0.5)
    ap.add_argument("--dummy", action="store_true", help="random scores, harness smoke test")
    args = ap.parse_args()

    import pandas as pd  # local import keeps the file importable without deps installed
    import yaml

    costs = yaml.safe_load((ROOT / "config/costs.yaml").read_text())
    cfg = yaml.safe_load((ROOT / "config/config.yaml").read_text())

    if args.dummy:
        import numpy as np

        rng = np.random.default_rng(cfg["seed"])
        n = 5000
        df = pd.DataFrame(
            {
                "order_id": [f"ORD_{i:06d}" for i in range(n)],
                "order_ts": pd.date_range("2025-04-01", periods=n, freq="8min"),
                "order_value_inr": rng.lognormal(7.2, 0.6, n),
                "p_abuse": rng.random(n),
                "y_true": rng.binomial(1, 0.032, n),
            }
        )
    else:
        df = pd.read_parquet(args.scores)

    validate(df)

    out = {
        "run_id": str(uuid.uuid4())[:8],
        "git_sha": git_sha(),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "dummy": bool(args.dummy),
        "split": cfg["split"],
        "n_test_orders": int(len(df)),
        "n_test_abuse": int(df["y_true"].sum()),
        "ranking": ranking_metrics(df["y_true"], df["p_abuse"]),
        "threshold": threshold_metrics(df["y_true"], df["p_abuse"], args.threshold),
        "budget": budget_metrics(df, costs["analyst_daily_capacity"]),
        "calibration": calibration_metrics(df["y_true"], df["p_abuse"]),
        "money": money_metrics(df, costs),
        "rings": ring_metrics(),
        "exceptions": [],
    }

    REPORTS.mkdir(exist_ok=True)
    path = REPORTS / "metrics.json"
    path.write_text(json.dumps(out, indent=2, default=str))
    print(f"wrote {path}")
    print(json.dumps({k: out[k] for k in ("ranking", "threshold", "money")}, indent=2, default=str))


if __name__ == "__main__":
    main()
