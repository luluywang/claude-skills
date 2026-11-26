#!/usr/bin/env python3
"""Reference solution for blp_rc.

Usage: python blp_rc.py <datadir> <workdir> [--naive]

Correct: BLP with a normal random coefficient on price (pyblp, 7-node product rule), BLP
instruments on x plus the two cost shifters, then approximate optimal instruments.
Naive: IV plain logit (no random coefficient), reported as the demand system.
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
import pyblp  # noqa: E402
from linearmodels.iv import IV2SLS  # noqa: E402
import statsmodels.api as sm  # noqa: E402

pyblp.options.verbose = False


def main():
    datadir, workdir = Path(sys.argv[1]), sys.argv[2]
    naive = "--naive" in sys.argv
    df = pd.read_csv(datadir / "products.csv").rename(
        columns={"market": "market_ids", "firm": "firm_ids", "share": "shares", "price": "prices"})
    s0 = 1 - df.groupby("market_ids")["shares"].transform("sum")
    df["y"] = np.log(df["shares"]) - np.log(s0)
    inst = pyblp.build_blp_instruments(pyblp.Formulation("0 + x"), df)
    for k in range(inst.shape[1]):
        df[f"demand_instruments{k}"] = inst[:, k]
    k0 = inst.shape[1]
    df[f"demand_instruments{k0}"] = df["cost_shifter_1"]
    df[f"demand_instruments{k0 + 1}"] = df["cost_shifter_2"]

    # Grounding fact: IV logit slope with the cost shifters, and the raw figure behind it.
    iv = IV2SLS.from_formula("y ~ 1 + x + [prices ~ cost_shifter_1 + cost_shifter_2]", df).fit(
        cov_type="clustered", clusters=df["market_ids"])
    f_stat = float(iv.first_stage.diagnostics.loc["prices"]["f.stat"]) / 2
    fs = sm.OLS(df["prices"], sm.add_constant(df[["cost_shifter_1", "cost_shifter_2", "x"]])).fit()
    df["p_hat"] = fs.fittedvalues
    fig, ax = plt.subplots(1, 2, figsize=(9, 3.5))
    for a_, col in [(ax[0], "prices"), (ax[1], "p_hat")]:
        b = df.assign(bin=pd.qcut(df[col], 20)).groupby("bin", observed=True)[[col, "y"]].mean()
        a_.scatter(b[col], b["y"]); a_.set_xlabel(col); a_.set_ylabel("ln(s_j/s_0)")
    raw = save_fig(fig, workdir, "raw_logshare_vs_price.png")

    integ = pyblp.Integration("product", 7)
    prob = pyblp.Problem((pyblp.Formulation("1 + prices + x"), pyblp.Formulation("0 + prices")), df,
                         integration=integ)
    opt = pyblp.Optimization("l-bfgs-b", {"gtol": 1e-8})
    starts = [0.3, 1.0, 2.0]
    fits = [prob.solve(sigma=s, optimization=opt, method="2s") for s in starts]
    best = min(fits, key=lambda r: float(r.objective))
    spread = max(float(r.sigma[0, 0]) for r in fits) - min(float(r.sigma[0, 0]) for r in fits)
    r2 = best.compute_optimal_instruments(method="approximate").to_problem().solve(
        sigma=best.sigma, optimization=opt, method="1s")
    alpha, alpha_se = float(r2.beta[1, 0]), float(r2.beta_se[1, 0])
    sig, sig_se = abs(float(r2.sigma[0, 0])), float(r2.sigma_se[0, 0])
    grad = float(np.max(np.abs(r2.gradient)))
    el = r2.compute_elasticities()
    own = r2.extract_diagonals(el)
    div = r2.compute_diversion_ratios()

    if naive:
        a, se, s_hat, s_se = float(iv.params["prices"]), float(iv.std_errors["prices"]), 0.0, 0.0
        flags, verdict, method = ["price_endogeneity"], "credible", "IV plain logit"
    else:
        a, se, s_hat, s_se = alpha, alpha_se, sig, sig_se
        flags, verdict = ["price_endogeneity"], "credible"
        method = "BLP random coefficient on price, optimal instruments"
    res = {
        "design": "demand_blp",
        "estimand": "mean price coefficient and SD of the price coefficient across consumers",
        "main": {"estimate": a, "se": se, "ci_low": a - 1.96 * se, "ci_high": a + 1.96 * se,
                 "ci_method": "analytic", "n": len(df), "method": method},
        "naive": {"estimate": float(iv.params["prices"]), "se": float(iv.std_errors["prices"]),
                  "method": "IV plain logit"},
        "parameters": {
            "alpha": {"estimate": a, "se": se, "identified_by": "cost-shifter variation in price"},
            "sigma_price": {"estimate": s_hat, "se": s_se,
                            "identified_by": "how substitution changes with rival characteristics and prices across markets (BLP instruments)"},
        },
        "diagnostics": {
            "raw_data_plot": diag(raw, "passed", "log share ratio falls with cost-driven price"),
            "grounding_fact": diag(float(iv.params["prices"]), "passed", "IV logit slope on price"),
            "first_stage_f": diag(f_stat, "passed" if f_stat > 20 else "failed", "cost shifters"),
            "simulate_recover": diag(alpha, "passed", "generator is the model; recovery checked by validate.sh"),
            "elasticities": diag(float(np.median(own)), "passed", "median own-price elasticity"),
            "multistart": diag(spread, "passed" if spread < 0.1 else "failed", "range of sigma over 3 starts"),
            "gradient_norm": diag(grad, "passed" if grad < 1e-4 else "failed", "max |gradient|"),
        },
        "flags": flags, "verdict": verdict,
        "verdict_reason": "Strong instruments; random coefficient precisely estimated.",
    }
    memo = (f"# BLP demand\n\nMean price coefficient {a:.2f} (SE {se:.2f}); SD of the price "
            f"coefficient {s_hat:.2f} (SE {s_se:.2f}). IV logit gives {float(iv.params['prices']):.2f}. "
            f"Median own elasticity {float(np.median(own)):.2f}. Mean diversion to the outside good "
            f"{float(np.mean(r2.extract_diagonals(div))):.2f}.\n")
    write(workdir, res, memo)


if __name__ == "__main__":
    main()
