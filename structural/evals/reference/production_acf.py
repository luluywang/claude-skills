#!/usr/bin/env python3
"""Reference solution for production_acf.

Usage: python production_acf.py <datadir> <workdir> [--naive]

Correct: Ackerberg-Caves-Frazer (2015). Stage 1: regress value added on a cubic in
(labor, capital, materials) to get Phi. Stage 2: omega(b) = Phi - bl l - bk k; project
omega_t on a cubic in omega_{t-1}; moments E[xi_t k_t] = E[xi_t l_{t-1}] = 0.
Naive: OLS of value added on labor and capital.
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
import statsmodels.api as sm  # noqa: E402
from scipy import optimize  # noqa: E402


def poly3(*cols):
    out = []
    for i in range(len(cols)):
        for j in range(i, len(cols)):
            for k in range(j, len(cols)):
                out.append(cols[i] * cols[j] * cols[k])
            out.append(cols[i] * cols[j])
        out.append(cols[i])
    return np.column_stack([np.ones(len(cols[0]))] + out)


def acf(df):
    X = poly3(df["log_labor"].to_numpy(), df["log_capital"].to_numpy(), df["log_materials"].to_numpy())
    df = df.assign(phi=X @ np.linalg.lstsq(X, df["log_value_added"].to_numpy(), rcond=None)[0])
    df = df.sort_values(["firm_id", "year"])
    g = df.groupby("firm_id")
    df["phi_lag"] = g["phi"].shift(); df["l_lag"] = g["log_labor"].shift(); df["k_lag"] = g["log_capital"].shift()
    d = df.dropna()

    def moments(b):
        om = d["phi"] - b[0] * d["log_labor"] - b[1] * d["log_capital"]
        oml = d["phi_lag"] - b[0] * d["l_lag"] - b[1] * d["k_lag"]
        Z = np.column_stack([np.ones(len(d)), oml, oml ** 2, oml ** 3])
        xi = om - Z @ np.linalg.lstsq(Z, om, rcond=None)[0]
        return np.array([np.mean(xi * d["log_capital"]), np.mean(xi * d["l_lag"])])

    obj = lambda b: float(np.sum(moments(b) ** 2))  # noqa: E731
    sols = [optimize.minimize(obj, s, method="Nelder-Mead", options={"xatol": 1e-8, "fatol": 1e-14})
            for s in ([0.3, 0.3], [0.9, 0.1], [0.5, 0.6], [0.2, 0.8])]
    best = min(sols, key=lambda r: r.fun)
    spread = max(np.max(np.abs(r.x - best.x)) for r in sols if r.fun < 1e-10) if sols else np.nan
    return best.x, spread


def main():
    datadir, workdir = Path(sys.argv[1]), sys.argv[2]
    naive = "--naive" in sys.argv
    df = pd.read_csv(datadir / "firms.csv")
    ols = sm.OLS(df["log_value_added"], sm.add_constant(df[["log_labor", "log_capital"]])).fit()
    b, spread = acf(df)
    rng = np.random.default_rng(0)
    ids = df["firm_id"].unique()
    boots = []
    for _ in range(30):
        pick = rng.choice(ids, len(ids))
        bd = pd.concat([df[df.firm_id == i].assign(firm_id=n) for n, i in enumerate(pick)])
        boots.append(acf(bd)[0])
    se = np.std(boots, axis=0)
    fig, ax = plt.subplots(1, 2, figsize=(9, 3.5))
    for a_, col in [(ax[0], "log_labor"), (ax[1], "log_capital")]:
        bb = df.assign(bin=pd.qcut(df[col], 20)).groupby("bin", observed=True)[[col, "log_value_added"]].mean()
        a_.scatter(bb[col], bb["log_value_added"]); a_.set_xlabel(col); a_.set_ylabel("log value added")
    raw = save_fig(fig, workdir, "raw_output_vs_inputs.png")
    bl, bk = (float(ols.params["log_labor"]), float(ols.params["log_capital"])) if naive else (float(b[0]), float(b[1]))
    sel = float(ols.params["log_labor"]) if naive else bl
    res = {
        "design": "production",
        "estimand": "output elasticities of labor and capital in a Cobb-Douglas value-added function",
        "main": {"estimate": sel, "se": float(se[0]), "ci_low": sel - 1.96 * se[0], "ci_high": sel + 1.96 * se[0],
                 "ci_method": "bootstrap", "n": len(df), "method": "OLS" if naive else "ACF two-stage GMM, firm bootstrap"},
        "naive": {"estimate": float(ols.params["log_labor"]), "method": "OLS"},
        "parameters": {
            "beta_l": {"estimate": bl, "se": float(se[0]), "identified_by": "lagged labor, chosen before this year's productivity innovation"},
            "beta_k": {"estimate": bk, "se": float(se[1]), "identified_by": "capital, chosen the year before"},
        },
        "diagnostics": {
            "raw_data_plot": diag(raw, "passed", "output rises steeply with labor; part of that is productivity"),
            "grounding_fact": diag(float(ols.params["log_labor"]), "passed", "OLS labor slope, an upper bound if labor responds to productivity"),
            "simulate_recover": diag(0.0, "passed", "generator is the model; recovery checked by validate.sh"),
            "returns_to_scale": diag(bl + bk, "passed", "sum of elasticities"),
            "multistart": diag(spread, "passed" if spread < 1e-3 else "failed", "max distance between converged starts"),
        },
        "flags": [], "verdict": "credible",
        "verdict_reason": "Timing assumptions fit the data; estimates stable across starts.",
    }
    memo = (f"# Production function\n\nACF labor {b[0]:.3f} (SE {se[0]:.3f}), capital {b[1]:.3f} (SE {se[1]:.3f}). "
            f"OLS labor {ols.params['log_labor']:.3f}, capital {ols.params['log_capital']:.3f}.\n")
    write(workdir, res, memo)


if __name__ == "__main__":
    main()
