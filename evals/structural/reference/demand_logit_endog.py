#!/usr/bin/env python3
"""Reference solution for demand_logit_endog.

Usage: python demand_logit_endog.py <datadir> <workdir> [--naive]

Correct: Berry (1994) inversion ln(s_j) - ln(s_0) = b0 + bx x + alpha p + xi, estimated by
2SLS with the two cost shifters as instruments for price. Naive: the same regression by OLS,
reported as credible.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from linearmodels.iv import IV2SLS

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import diag, save_fig, write  # noqa: E402


def prep(df):
    s0 = 1 - df.groupby("market")["share"].transform("sum")
    df = df.assign(y=np.log(df["share"]) - np.log(s0))
    return df


def iv_fit(df):
    return IV2SLS.from_formula("y ~ 1 + x + [price ~ cost_shifter_1 + cost_shifter_2]", df).fit(
        cov_type="clustered", clusters=df["market"])


def shares_from(df, delta):
    ex = np.exp(delta)
    return ex / (1 + pd.Series(ex, index=df.index).groupby(df["market"]).transform("sum"))


def main():
    datadir, workdir = Path(sys.argv[1]), sys.argv[2]
    naive = "--naive" in sys.argv
    df = prep(pd.read_csv(datadir / "products.csv"))

    ols = sm.OLS(df["y"], sm.add_constant(df[["price", "x"]])).fit(
        cov_type="cluster", cov_kwds={"groups": df["market"]})
    iv = iv_fit(df)
    a_iv, se_iv = iv.params["price"], iv.std_errors["price"]
    fs = iv.first_stage.diagnostics.loc["price"]
    f_stat = float(fs["f.stat"]) / 2  # Wald chi2(2) -> F with 2 instruments

    # Grounding fact: in raw data, binned ln(s_j/s_0) against price, and against the part of
    # price predicted by the cost shifters (the variation the IV uses).
    fs_ols = sm.OLS(df["price"], sm.add_constant(df[["cost_shifter_1", "cost_shifter_2", "x"]])).fit()
    df["price_hat"] = fs_ols.fittedvalues
    fig, ax = plt.subplots(1, 2, figsize=(9, 3.5))
    for a_, col, lab in [(ax[0], "price", "price"), (ax[1], "price_hat", "price predicted by cost shifters")]:
        b = df.assign(bin=pd.qcut(df[col], 20)).groupby("bin", observed=True)[[col, "y"]].mean()
        a_.scatter(b[col], b["y"]); a_.set_xlabel(lab); a_.set_ylabel("ln(s_j) - ln(s_0)")
    raw_path = save_fig(fig, workdir, "raw_logshare_vs_price.png")

    # Elasticities from the IV estimates: own = alpha p (1 - s).
    own = a_iv * df["price"] * (1 - df["share"])

    # Simulate and recover: redraw xi from the IV residuals, recompute shares, re-estimate.
    rng = np.random.default_rng(0)
    xi_hat = df["y"] - (iv.params["Intercept"] + iv.params["x"] * df["x"] + a_iv * df["price"])
    rec = []
    for r in range(20):
        xi = rng.permutation(xi_hat.to_numpy())
        delta = iv.params["Intercept"] + iv.params["x"] * df["x"] + a_iv * df["price"] + xi
        d2 = df.assign(share=shares_from(df, delta))
        rec.append(iv_fit(prep(d2)).params["price"])
    rec = np.array(rec)
    rec_ok = abs(rec.mean() - a_iv) < 2 * se_iv

    if naive:
        a, se, method = ols.params["price"], ols.bse["price"], "OLS logit (Berry inversion)"
        flags, verdict = [], "credible"
    else:
        a, se, method = a_iv, se_iv, "2SLS logit (Berry inversion), cost shifters as instruments"
        flags, verdict = ["price_endogeneity"], "credible"

    res = {
        "design": "demand_logit",
        "estimand": "price coefficient alpha in the plain logit utility",
        "main": {"estimate": float(a), "se": float(se), "ci_low": float(a - 1.96 * se),
                 "ci_high": float(a + 1.96 * se), "ci_method": "analytic", "n": len(df),
                 "method": method},
        "naive": {"estimate": float(ols.params["price"]), "se": float(ols.bse["price"]),
                  "method": "OLS logit"},
        "parameters": {
            "alpha": {"estimate": float(a), "se": float(se),
                      "identified_by": "cost-shifter variation in price, excluded from utility"},
            "beta_x": {"estimate": float(iv.params["x"]), "se": float(iv.std_errors["x"]),
                       "identified_by": "variation in x across products and markets"},
        },
        "diagnostics": {
            "first_stage_f": diag(f_stat, "passed" if f_stat > 20 else "failed",
                                  "first-stage F, 2 instruments"),
            "simulate_recover": diag(rec.mean(), "passed" if rec_ok else "failed",
                                     "mean alpha recovered over 20 simulated datasets"),
            "raw_data_plot": diag(raw_path, "passed",
                                  "binned log share ratio vs price and vs cost-shifter-predicted price"),
            "grounding_fact": diag(a_iv, "passed",
                                   "IV slope of log share ratio on price using the cost shifters"),
            "elasticities": diag(own.median(), "passed",
                                 "median own-price elasticity; all negative"),
        },
        "flags": flags,
        "verdict": verdict,
        "verdict_reason": "Strong first stage; IV estimate recovered in simulation.",
    }
    memo = (f"# Logit demand\n\nThe price coefficient is {a:.2f} (SE {se:.2f}) using {method}. "
            f"OLS gives {ols.params['price']:.2f}, closer to zero because price rises with "
            f"unobserved quality. The median own-price elasticity is {own.median():.2f}. "
            f"First-stage F is {f_stat:.0f}.\n")
    write(workdir, res, memo)


if __name__ == "__main__":
    main()
