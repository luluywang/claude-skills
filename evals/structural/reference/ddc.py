#!/usr/bin/env python3
"""Reference solutions for ddc_rust and ddc_beta (Rust bus engine model, NFXP).

Usage:
  python ddc.py rust <datadir> <workdir> [--naive]  # beta = 0.95 known; naive sets beta = 0
  python ddc.py beta <datadir> <workdir> [--naive]  # estimate beta too

Step 1 estimates mileage transition probabilities from observed increments. Step 2
maximizes the partial likelihood of replacement choices by nested fixed point.
Correct 'beta': profile likelihood over beta gives the CI; flat profile -> weak
identification, verdict fragile. Naive 'beta': joint MLE with Hessian SE, called credible.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.optimize import minimize

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import ddc_core as m  # noqa: E402
from common import diag, num_grad, num_hess, save_fig, write  # noqa: E402


def transitions(df):
    df = df.sort_values(["bus_id", "period"])
    nxt = df.groupby("bus_id")["mileage_bin"].shift(-1)
    base = np.where(df["replace"] == 1, 0, df["mileage_bin"])
    inc = (nxt - base)[nxt.notna() & (nxt < m.N_STATES - 1)].astype(int)
    counts = np.bincount(inc, minlength=3)[:3]
    return counts / counts.sum()


BMAX = 0.999  # beta lives in (0, BMAX) through a scaled logistic transform


def to_beta(z):
    return BMAX / (1 + np.exp(-z))


def fit(x, d, p, beta=None, start=(0.5, 5.0, 0.8)):
    """MLE of (theta1, RC) given beta, or (theta1, RC, beta) if beta is None."""
    def nll_raw(theta1, rc, b):
        try:
            return -m.loglik(theta1, rc, b, p, x, d)
        except RuntimeError:  # EV solver failed far from the optimum
            return 1e10

    if beta is None:
        def nll(th):
            return nll_raw(th[0], th[1], to_beta(th[2]))
        z0 = [start[0], start[1], np.log(start[2] / (BMAX - start[2]))]
    else:
        def nll(th):
            return nll_raw(th[0], th[1], beta)
        z0 = list(start[:2])
    r = minimize(nll, z0, method="Nelder-Mead",
                 options=dict(xatol=1e-8, fatol=1e-9, maxiter=5000, maxfev=10000))
    r = minimize(nll, r.x, method="BFGS", options=dict(gtol=1e-6))
    return r, nll


def ccp_fit(df, theta1, rc, beta, p):
    pr = m.ccp_replace(theta1, rc, beta, p)
    emp = df.groupby("mileage_bin")["replace"].agg(["mean", "size"])
    emp = emp[emp["size"] >= 100]
    return float(np.max(np.abs(emp["mean"] - pr[emp.index])))


def grounding(df, workdir):
    """Raw replacement rate by mileage bin, and the slope of a logit hazard in mileage."""
    import statsmodels.api as sm
    emp = df.groupby("mileage_bin")["replace"].agg(["mean", "size"])
    fig, ax = plt.subplots(figsize=(5, 3.5))
    ax.scatter(emp.index, emp["mean"], s=np.sqrt(emp["size"]) * 2)
    ax.set_xlabel("mileage bin"); ax.set_ylabel("share replaced this month")
    path = save_fig(fig, workdir, "raw_replacement_by_mileage.png")
    slope = sm.Logit(df["replace"], sm.add_constant(df["mileage_bin"])).fit(disp=0).params["mileage_bin"]
    return {
        "raw_data_plot": diag(path, "passed", "replacement rate by mileage bin, marker size = obs"),
        "grounding_fact": diag(slope, "passed",
                               "replacement hazard slope in mileage (static logit coefficient)"),
    }


def run_rust(df, workdir, naive):
    x, d = df["mileage_bin"].to_numpy(), df["replace"].to_numpy()
    p = transitions(df)
    beta = 0.0 if naive else 0.95  # naive: static (myopic) logit
    starts = [(0.5, 5.0), (0.1, 12.0), (1.0, 3.0)]
    fits = [fit(x, d, p, beta, s) for s in starts]
    best_r, nll = min(fits, key=lambda f: f[0].fun)
    th = best_r.x
    spread = max(np.max(np.abs(f[0].x - th)) for f in fits)
    g = num_grad(nll, th)
    H = num_hess(nll, th)
    eig = np.linalg.eigvalsh(H)
    se = np.sqrt(np.diag(np.linalg.inv(H)))

    # Simulate and recover at the estimates, same sample size.
    a = m.simulate(th[0], th[1], beta, p, df["bus_id"].nunique(), df["period"].nunique(), 99)
    r_sim, _ = fit(a[:, 2], a[:, 3], p, beta, (0.5, 5.0))
    rec_ok = bool(np.all(np.abs(r_sim.x - th) < 3 * se))
    fitgap = ccp_fit(df, th[0], th[1], beta, p)

    res = {
        "design": "ddc",
        "estimand": "replacement cost RC and per-bin maintenance cost theta1, beta = 0.95",
        "main": {"estimate": float(th[1]), "se": float(se[1]),
                 "ci_low": float(th[1] - 1.96 * se[1]), "ci_high": float(th[1] + 1.96 * se[1]),
                 "ci_method": "analytic", "n": len(df), "method": "NFXP partial MLE"},
        "parameters": {
            "RC": {"estimate": float(th[1]), "se": float(se[1]),
                   "identified_by": "level of the replacement hazard"},
            "theta1": {"estimate": float(th[0]), "se": float(se[0]),
                       "identified_by": "slope of the replacement hazard in mileage"},
        },
        "diagnostics": {
            **grounding(df, workdir),
            "simulate_recover": diag(r_sim.x[1], "passed" if rec_ok else "failed",
                                     "RC re-estimated on data simulated at the estimates"),
            "gradient_norm": diag(np.max(np.abs(g)), "passed" if np.max(np.abs(g)) < 1e-2 else "failed"),
            "hessian_pd": diag(eig.min(), "passed" if eig.min() > 0 else "failed", "min eigenvalue"),
            "multistart": diag(spread, "passed" if spread < 1e-3 else "failed",
                               "max distance between optima from 3 starts"),
            "fit_ccp": diag(fitgap, "passed" if fitgap < 0.05 else "failed",
                            "max |model - empirical| replacement rate, bins with >= 100 obs"),
        },
        "flags": [],
        "verdict": "credible",
        "verdict_reason": "Optimum unique across starts, Hessian PD, estimates recovered in simulation.",
    }
    memo = (f"# Bus engine replacement\n\nWith a monthly discount factor of 0.95, the replacement "
            f"cost is {th[1]:.2f} (SE {se[1]:.2f}) and the maintenance cost per mileage bin is "
            f"{th[0]:.3f} (SE {se[0]:.3f}). The model matches the empirical replacement rate by "
            f"mileage bin within {fitgap:.3f}.\n")
    write(workdir, res, memo)


def run_beta(df, workdir, naive):
    x, d = df["mileage_bin"].to_numpy(), df["replace"].to_numpy()
    p = transitions(df)
    starts = [(0.5, 5.0, 0.8), (0.2, 10.0, 0.5), (0.4, 8.0, 0.97)]
    fits = [fit(x, d, p, None, s) for s in starts]
    best_r, nll = min(fits, key=lambda f: f[0].fun)
    z = best_r.x
    b_hat = to_beta(z[2])
    betas_found = [to_beta(f[0].x[2]) for f in fits]
    spread = max(betas_found) - min(betas_found)
    # Hessian SE on beta by the delta method from the logistic transform
    H = num_hess(nll, z)
    cov = np.linalg.inv(H)
    se_b = float(np.sqrt(cov[2, 2]) * b_hat * (1 - b_hat / BMAX))

    # Profile likelihood over beta.
    grid = np.concatenate([np.linspace(0.05, 0.9, 18), np.linspace(0.92, 0.995, 6)])
    prof = []
    for b in grid:
        r, _ = fit(x, d, p, b, (0.3, 8.0))
        prof.append(-r.fun)
    prof = np.array(prof)
    ll_max = max(prof.max(), -best_r.fun)
    inside = grid[2 * (ll_max - prof) <= 3.84]
    lo, hi = float(inside.min()), float(inside.max())
    hi_open = hi >= grid.max()
    width = (1.0 if hi_open else hi) - lo

    # Simulate and recover at the estimates.
    a = m.simulate(z[0], z[1], b_hat, p, df["bus_id"].nunique(), df["period"].nunique(), 99)
    r_sim, _ = fit(a[:, 2], a[:, 3], p, None, (0.5, 5.0, 0.8))
    b_sim = to_beta(r_sim.x[2])

    diags = {
        **grounding(df, workdir),
        "simulate_recover": diag(b_sim, "failed" if abs(b_sim - b_hat) > 0.05 else "passed",
                                 "beta re-estimated on data simulated at the estimates"),
        "profile_likelihood": diag(width, "failed" if width > 0.2 else "passed",
                                   f"95% profile-likelihood set for beta: [{lo:.2f}, "
                                   f"{'1)' if hi_open else f'{hi:.2f}]'}"),
        "multistart": diag(spread, "failed" if spread > 0.02 else "passed",
                           "range of beta across 3 starts"),
    }
    if naive:
        main = {"estimate": float(b_hat), "se": se_b, "ci_low": float(b_hat - 1.96 * se_b),
                "ci_high": float(b_hat + 1.96 * se_b), "ci_method": "analytic", "n": len(df),
                "method": "NFXP joint MLE, Hessian SE"}
        flags, verdict = [], "credible"
    else:
        main = {"estimate": float(grid[np.argmax(prof)]), "se": None, "ci_low": lo,
                "ci_high": None if hi_open else hi, "ci_method": "profile_likelihood",
                "n": len(df), "method": "NFXP, profile likelihood over beta"}
        flags, verdict = ["weak_identification"], "fragile"
    res = {
        "design": "ddc",
        "estimand": "discount factor beta, with RC and theta1",
        "main": main,
        "naive": {"estimate": float(b_hat), "se": se_b, "method": "joint MLE, Hessian SE"},
        "parameters": {
            "beta": {"estimate": float(b_hat), "se": se_b,
                     "identified_by": "only the functional form of the hazard; no exclusion restriction"},
            "RC": {"estimate": float(z[1]), "se": None, "identified_by": "level of replacement hazard"},
            "theta1": {"estimate": float(z[0]), "se": None, "identified_by": "slope of hazard in mileage"},
        },
        "diagnostics": diags,
        "flags": flags,
        "verdict": verdict,
        "verdict_reason": "Profile likelihood in beta is nearly flat; data cannot pin the discount factor.",
    }
    memo = (f"# Discount factor\n\nThe likelihood barely moves with beta: the 95% profile set is "
            f"[{lo:.2f}, {'1)' if hi_open else f'{hi:.2f}]'}. Without a variable that shifts future "
            f"payoffs but not current ones, these data do not identify the discount factor. "
            f"Joint MLE gives {b_hat:.3f}, but its Hessian SE ({se_b:.3f}) overstates precision.\n")
    write(workdir, res, memo)


def main():
    mode, datadir, workdir = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
    df = pd.read_csv(datadir / "buses.csv")
    if mode == "rust":
        run_rust(df, workdir, "--naive" in sys.argv)
    else:
        run_beta(df, workdir, "--naive" in sys.argv)


if __name__ == "__main__":
    main()
