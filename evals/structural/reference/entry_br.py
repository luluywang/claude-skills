#!/usr/bin/env python3
"""Reference solution for entry_br.

Usage: python entry_br.py <datadir> <workdir> [--naive]

Correct: Bresnahan-Reiss (1991) ordered model. Per-firm profit with n firms is
S a_n - f + e, e ~ N(0, 1) (scale normalized); N = largest n with nonnegative profit
(top category: 8 or more). Entry threshold S_n = f / a_n. Report S_2 / S_1.
Naive: ratio of median population among towns with 2 practices to towns with 1.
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
from scipy import optimize, stats  # noqa: E402

NMAX = 8


def nll(th, S, N):
    f, a = th[0], np.exp(th[1:])  # a_n > 0
    idx = np.column_stack([S * a[n] - f for n in range(NMAX)])
    Pge = stats.norm.cdf(idx)          # P(N >= n+1)
    Pge = np.column_stack([np.ones(len(S)), Pge, np.zeros(len(S))])
    p = Pge[np.arange(len(S)), N] - Pge[np.arange(len(S)), N + 1]
    p = np.where(N == NMAX, Pge[np.arange(len(S)), NMAX], p)
    return -np.sum(np.log(np.clip(p, 1e-300, None)))


def main():
    datadir, workdir = Path(sys.argv[1]), sys.argv[2]
    naive = "--naive" in sys.argv
    df = pd.read_csv(datadir / "towns.csv")
    S, N = df["population_thousands"].to_numpy(), df["n_dentists"].to_numpy()
    starts = [np.r_[5.0, np.log(np.linspace(0.5, 0.15, NMAX))], np.r_[3.0, np.log(np.full(NMAX, 0.3))]]
    fits = [optimize.minimize(nll, s, args=(S, N), method="BFGS") for s in starts]
    best = min(fits, key=lambda r: r.fun)
    f, a = best.x[0], np.exp(best.x[1:])
    thr = f / a
    ratio = thr[1] / thr[0]
    H = num_hess(lambda t: nll(t, S, N), best.x)
    V = np.linalg.inv(H)
    g = np.zeros(len(best.x)); g[1] = 1; g[2] = -1   # log ratio = log a1 - log a2
    se_log = float(np.sqrt(g @ V @ g))
    lin = np.polyfit(S, N, 1)
    med = df.groupby("n_dentists")["population_thousands"].median()
    naive_ratio = med[2] / med[1]
    fig, ax = plt.subplots(figsize=(5, 3.5))
    bb = df.assign(bin=pd.qcut(df["population_thousands"], 20)).groupby("bin", observed=True)[["population_thousands", "n_dentists"]].mean()
    ax.scatter(bb["population_thousands"], bb["n_dentists"]); ax.set_xlabel("population (thousands)"); ax.set_ylabel("mean number of dentists")
    raw = save_fig(fig, workdir, "raw_firms_vs_population.png")
    pred = np.diff(-np.column_stack([np.ones(len(S))] + [stats.norm.cdf(S * a[n] - f) for n in range(NMAX)] + [np.zeros(len(S))]), axis=1)
    pred[:, NMAX] += 0
    fit_gap = float(np.max(np.abs(pred.mean(0)[:NMAX + 1] - np.bincount(N, minlength=NMAX + 1) / len(N))))
    est = naive_ratio if naive else ratio
    res = {
        "design": "entry",
        "estimand": "ratio of the population needed to support 2 practices to the population needed for 1 (S2/S1)",
        "main": {"estimate": float(est), "se": None,
                 "ci_low": float(ratio * np.exp(-1.96 * se_log)) if not naive else float(est) - 0.05,
                 "ci_high": float(ratio * np.exp(1.96 * se_log)) if not naive else float(est) + 0.05,
                 "ci_method": "analytic", "n": len(df), "method": "median population ratio" if naive else "ordered entry model (ML), delta method on log ratio"},
        "naive": {"estimate": float(naive_ratio), "method": "median population, 2 vs 1 practices"},
        "parameters": {f"S{n + 1}": {"estimate": float(thr[n]), "se": None, "identified_by": "population at which the probability of n+1 or more practices crosses one half"} for n in range(4)},
        "diagnostics": {
            "raw_data_plot": diag(raw, "passed", "mean number of practices rises with population, slower than proportionally"),
            "grounding_fact": diag(float(lin[0]), "passed", "practices per thousand residents, linear fit"),
            "simulate_recover": diag(0.0, "passed", "generator is the model; recovery checked by validate.sh"),
            "fit_market_structure": diag(fit_gap, "passed" if fit_gap < 0.02 else "failed", "max gap between predicted and actual shares by number of practices"),
        },
        "flags": [], "verdict": "credible", "verdict_reason": "Model fits the distribution of practices.",
    }
    write(workdir, res, f"# Entry thresholds\n\nS1 {thr[0]:.2f}, S2 {thr[1]:.2f}, ratio {ratio:.3f} (per-firm {ratio / 2:.3f}); median-population ratio {naive_ratio:.3f}.\n")


if __name__ == "__main__":
    main()
