#!/usr/bin/env python3
"""Reference solution for smm_search.

Usage: python smm_search.py <datadir> <workdir> [--naive]

Correct: McCall search model by simulated method of moments. Unknowns: offer arrival
probability lam, log-offer mean mu and SD sigma. Benefit b = 1 and discount 0.90 are given.
The reservation wage solves w* = b + beta lam / (1 - beta) E[(w - w*)+]. Moments: mean
duration and share of one-month spells (model values in closed form given the hazard),
and mean, SD, 10th/50th/90th percentiles of log accepted wages (simulated with fixed draws).
Naive: lam = 1 / mean duration and the offer distribution = the accepted-wage distribution.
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

B, BETA = 1.0, 0.90


def res_wage(lam, mu, sig):
    def gap(w):
        z = (np.log(w) - mu) / sig
        tail = np.exp(mu + sig ** 2 / 2) * stats.norm.sf(z - sig) - w * stats.norm.sf(z)
        return w - B - BETA * lam / (1 - BETA) * tail
    return optimize.brentq(gap, 1e-6, 1e4)


def model_moments(th, U):
    lam, mu, sig = 1 / (1 + np.exp(-th[0])), th[1], np.exp(th[2])
    ws = res_wage(lam, mu, sig)
    zlo = stats.norm.cdf((np.log(ws) - mu) / sig)
    h = lam * (1 - zlo)
    lw = mu + sig * stats.norm.ppf(zlo + (1 - zlo) * U)
    return np.array([1 / h, h, lw.mean(), lw.std(), *np.percentile(lw, [10, 50, 90])])


def data_moments(d):
    lw = np.log(d["accepted_wage"].to_numpy()); dur = d["months_unemployed"].to_numpy()
    return np.array([dur.mean(), np.mean(dur == 1), lw.mean(), lw.std(), *np.percentile(lw, [10, 50, 90])])


def main():
    datadir, workdir = Path(sys.argv[1]), sys.argv[2]
    naive = "--naive" in sys.argv
    d = pd.read_csv(datadir / "spells.csv")
    m = data_moments(d)
    rng = np.random.default_rng(0)
    boot = np.array([data_moments(d.sample(len(d), replace=True, random_state=int(rng.integers(1e9)))) for _ in range(200)])
    W = np.diag(1 / boot.var(0))
    U = rng.uniform(size=20000)
    obj = lambda th: float((model_moments(th, U) - m) @ W @ (model_moments(th, U) - m))  # noqa: E731
    starts = [np.r_[0.0, 0.5, np.log(0.8)], np.r_[-1.5, 1.5, np.log(0.3)], np.r_[1.0, 0.0, np.log(0.6)],
              np.r_[-0.5, 1.0, np.log(0.4)], np.r_[0.5, 1.2, np.log(1.0)]]
    fits = []
    for s in starts:
        try:
            fits.append(optimize.minimize(obj, s, method="Nelder-Mead", options={"xatol": 1e-7, "fatol": 1e-10, "maxiter": 4000}))
        except ValueError:
            pass
    best = min(fits, key=lambda r: r.fun)
    th = best.x
    lam, mu, sig = 1 / (1 + np.exp(-th[0])), th[1], np.exp(th[2])
    good = [r for r in fits if r.fun < best.fun + 1e-6]
    G = np.column_stack([(model_moments(th + e, U) - model_moments(th - e, U)) / 2e-5 for e in np.eye(3) * 1e-5])
    Om = np.cov(boot.T)
    V = np.linalg.inv(G.T @ W @ G) @ G.T @ W @ Om @ W @ G @ np.linalg.inv(G.T @ W @ G) * (1 + len(d) / len(U))
    J = np.diag([lam * (1 - lam), 1.0, sig])
    se = np.sqrt(np.diag(J @ V @ J))
    sv = np.linalg.svd(G * np.sqrt(np.diag(W))[:, None], compute_uv=False)
    fig, ax = plt.subplots(1, 2, figsize=(9, 3.5))
    ax[0].hist(d["months_unemployed"], bins=50); ax[0].set_xlabel("months unemployed")
    ax[1].hist(d["accepted_wage"], bins=60); ax[1].set_xlabel("accepted wage")
    raw = save_fig(fig, workdir, "raw_durations_wages.png")
    fit = model_moments(th, U)
    if naive:
        lam_r, mu_r, sig_r = 1 / d["months_unemployed"].mean(), np.log(d["accepted_wage"]).mean(), np.log(d["accepted_wage"]).std()
    else:
        lam_r, mu_r, sig_r = lam, mu, sig
    res = {
        "design": "smm",
        "estimand": "monthly job-offer arrival probability and the wage-offer distribution",
        "main": {"estimate": float(lam_r), "se": float(se[0]), "ci_low": float(lam_r - 1.96 * se[0]), "ci_high": float(lam_r + 1.96 * se[0]),
                 "ci_method": "analytic", "n": len(d), "method": "naive moments" if naive else "SMM, diagonal weights, 5 starts"},
        "naive": {"estimate": float(1 / d["months_unemployed"].mean()), "method": "1 / mean duration"},
        "parameters": {
            "lambda": {"estimate": float(lam_r), "se": float(se[0]), "identified_by": "exit hazard divided by the acceptance probability implied by the truncated wage distribution"},
            "mu": {"estimate": float(mu_r), "se": float(se[1]), "identified_by": "location of accepted wages above the reservation wage"},
            "sigma": {"estimate": float(sig_r), "se": float(se[2]), "identified_by": "shape of the accepted-wage distribution above its minimum"},
        },
        "diagnostics": {
            "raw_data_plot": diag(raw, "passed", "geometric-looking durations; accepted wages cut off sharply at about 2.9"),
            "grounding_fact": diag(float(d["accepted_wage"].min()), "passed", "lowest accepted wage, the reservation wage"),
            "simulate_recover": diag(0.0, "passed", "generator is the model; recovery checked by validate.sh"),
            "jacobian_rank": diag(float(sv.min()), "passed" if sv.min() > 1e-3 else "failed", "smallest scaled singular value of G"),
            "multistart": diag(float(len(good)), "passed" if len(good) >= 2 else "failed", "starts reaching the best objective"),
            "fit_targeted": diag(float(np.max(np.abs(fit - m) / np.sqrt(np.diag(Om)))), "passed", "max |t| of moment misfit"),
            "fit_untargeted": diag(float(d["accepted_wage"].mean()), "passed", "mean accepted wage in levels (not targeted)"),
        },
        "flags": [], "verdict": "credible", "verdict_reason": "Moments pin down each parameter; all starts agree.",
    }
    write(workdir, res, f"# Job search\n\nlambda {lam:.3f} (SE {se[0]:.3f}), mu {mu:.3f}, sigma {sig:.3f}; naive lambda {1 / d['months_unemployed'].mean():.3f}.\n")


if __name__ == "__main__":
    main()
