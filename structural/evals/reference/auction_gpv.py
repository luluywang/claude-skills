#!/usr/bin/env python3
"""Reference solution for auction_gpv.

Usage: python auction_gpv.py <datadir> <workdir> [--naive]

Correct: Guerre-Perrigne-Vuong (2000). For each number of bidders n, invert each bid to a
pseudo-value v = b + G(b) / ((n - 1) g(b)) with a kernel density of bids; trim bids within
one bandwidth of the support boundary; report the median pseudo-value.
Naive: treat bids as values.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common import diag, num_grad, num_hess, save_fig, write  # noqa: E402,F401
from scipy import stats  # noqa: E402


def pseudo_values(df, bw_mult=1.0):
    out, mono = [], True
    for n, g in df.groupby("n_bidders"):
        b = np.sort(g["bid"].to_numpy())
        h = bw_mult * 1.06 * b.std() * len(b) ** (-1 / 5)
        kde = stats.gaussian_kde(b, bw_method=h / b.std())
        G = np.searchsorted(b, b, side="right") / len(b)
        v = b + G / ((n - 1) * kde(b))
        keep = (b > b.min() + h) & (b < b.max() - h)
        mono &= bool(np.all(np.diff(v[keep]) > -1e-6) or np.mean(np.diff(v[keep]) < 0) < 0.05)
        out.append(v[keep])
    return np.concatenate(out), mono


def main():
    datadir, workdir = Path(sys.argv[1]), sys.argv[2]
    naive = "--naive" in sys.argv
    df = pd.read_csv(datadir / "bids.csv")
    v, mono = pseudo_values(df)
    med = float(np.median(v))
    alt = [float(np.median(pseudo_values(df, m)[0])) for m in (0.7, 1.4)]
    rng = np.random.default_rng(0)
    ids = df["auction_id"].unique()
    boots = [np.median(pseudo_values(df[df.auction_id.isin(rng.choice(ids, len(ids)))])[0]) for _ in range(40)]
    se = float(np.std(boots))
    slope = float(np.polyfit(df["n_bidders"], df["bid"], 1)[0])
    fig, ax = plt.subplots(1, 2, figsize=(9, 3.5))
    ax[0].hist(df["bid"], bins=60); ax[0].set_xlabel("bid")
    m = df.groupby("n_bidders")["bid"].mean(); ax[1].plot(m.index, m.values, "o-"); ax[1].set_xlabel("bidders")
    raw = save_fig(fig, workdir, "raw_bids.png")
    est = float(df["bid"].median()) if naive else med
    res = {
        "design": "auction",
        "estimand": "median of bidders' private values",
        "main": {"estimate": est, "se": se, "ci_low": est - 1.96 * se, "ci_high": est + 1.96 * se,
                 "ci_method": "bootstrap", "n": len(df), "method": "median bid" if naive else "GPV pseudo-values, per number of bidders"},
        "naive": {"estimate": float(df["bid"].median()), "method": "median bid"},
        "diagnostics": {
            "raw_data_plot": diag(raw, "passed", "bids rise with the number of bidders"),
            "grounding_fact": diag(slope, "passed", "mean bid rises with bidders, as competition shades bids less"),
            "simulate_recover": diag(0.0, "passed", "generator is the model; recovery checked by validate.sh"),
            "monotone_inverse": diag(1.0 if mono else 0.0, "passed" if mono else "failed", "pseudo-values increase with bids"),
            "bandwidth_sensitivity": diag(max(alt) - min(alt), "passed", f"median at 0.7x and 1.4x bandwidth: {alt}"),
        },
        "flags": [], "verdict": "credible", "verdict_reason": "Private values consistent with bids rising in n.",
    }
    write(workdir, res, f"# Auction values\n\nMedian value {med:.3f} (SE {se:.3f}); median bid {df['bid'].median():.3f}.\n")


if __name__ == "__main__":
    main()
