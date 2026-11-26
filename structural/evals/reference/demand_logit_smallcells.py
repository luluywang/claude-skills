#!/usr/bin/env python3
"""Reference solution for demand_logit_smallcells.

Usage: python demand_logit_smallcells.py <datadir> <workdir> [--naive]

Correct: Berry inversion ln(policies / households) on price with carrier and county fixed
effects (county FE absorb the outside share), 2SLS with a Hausman instrument (the carrier's
average premium in the other counties of the same state). Estimated on cells with at least
50 policies: log shares of cells with a handful of policies are noisy, and cells with zero
policies are missing, so in small cells only high-quality draws survive at high prices and
the price coefficient is biased toward zero. The old screen in carriers.csv is not applied:
it drops every agency carrier because direct writers report zero fee income, so the median
fee line is zero. Markups 1 / (|alpha| (1 - s)), policy-weighted, checked against the
annual-statement margin.
Naive: last year's screen, every cell, same IV; markups far above the statement margins.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from linearmodels.iv import IV2SLS

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import diag, save_fig, write  # noqa: E402

MIN_POLICIES = 50


def prep(d):
    d = d.assign(price=d["avg_premium"] / 100.0,               # hundreds of dollars
                 share=d["policies"] / d["households"])
    d["y"] = np.log(d["share"])
    g = d.groupby(["carrier", "state"])["price"]
    d["hausman"] = (g.transform("sum") - d["price"]) / (g.transform("count") - 1)
    return d.dropna(subset=["hausman"])


def iv_fit(d, y="y"):
    return IV2SLS.from_formula(f"{y} ~ 1 + C(carrier) + C(county) + [price ~ hausman]", d).fit(
        cov_type="clustered", clusters=d["county"])


def wavg_markup(d, alpha):
    mk = 100.0 / (abs(alpha) * (1 - d["share"]))                # dollars per policy
    return float(np.average(mk, weights=d["policies"])), mk


def main():
    datadir, workdir = Path(sys.argv[1]), sys.argv[2]
    naive = "--naive" in sys.argv
    pol = pd.read_csv(datadir / "policies.csv")
    car = pd.read_csv(datadir / "carriers.csv")
    car["statement_margin"] = (car["premium_revenue"] - car["claims_and_servicing_cost"]) / car["policies_written"]

    allc = prep(pol)
    if naive:
        keep = car.loc[car["passes_screen"] == 1, "carrier"]
        est = allc[allc["carrier"].isin(keep)]
    else:
        est = allc[allc["policies"] >= MIN_POLICIES]
    iv = iv_fit(est)
    a, se = float(iv.params["price"]), float(iv.std_errors["price"])
    f_stat = float(iv.first_stage.diagnostics.loc["price", "f.stat"])
    iv_all = iv_fit(allc)

    mk_avg, mk = wavg_markup(allc, a)
    mk_se = mk_avg * se / abs(a)
    by_car = allc.assign(mk=mk).groupby("carrier").apply(
        lambda g: np.average(g["mk"], weights=g["policies"]), include_groups=False).rename("model_margin")
    val = car.set_index("carrier").join(by_car)
    gap = float((val["model_margin"] - val["statement_margin"]).median())

    # Raw-data figure: binned log share against premium, within carrier (demeaned), for
    # small and large cells; and the cell-size distribution.
    fig, ax = plt.subplots(1, 2, figsize=(9, 3.5))
    dd = allc.assign(yd=allc["y"] - allc.groupby("carrier")["y"].transform("mean"),
                     pd_=allc["price"] - allc.groupby("carrier")["price"].transform("mean"))
    for lab, sub in [("cells with 50+ policies", dd[dd.policies >= 50]), ("cells with < 50", dd[dd.policies < 50])]:
        b = sub.assign(bin=pd.qcut(sub["pd_"], 15)).groupby("bin", observed=True)[["pd_", "yd"]].mean()
        ax[0].plot(b["pd_"], b["yd"], "o-", label=lab)
    ax[0].set_xlabel("premium minus carrier mean ($100)"); ax[0].set_ylabel("log share minus carrier mean"); ax[0].legend()
    ax[1].hist(np.log10(allc["policies"]), bins=40); ax[1].set_xlabel("log10 policies in the cell")
    raw = save_fig(fig, workdir, "raw_logshare_vs_premium.png")

    own = a * allc["price"] * (1 - allc["share"])
    rng = np.random.default_rng(0)
    xi_hat = est["y"] - iv.fitted_values["fitted_values"]
    rec = []
    for _ in range(10):
        e2 = est.assign(y2=iv.fitted_values["fitted_values"] + rng.permutation(xi_hat.to_numpy()))
        rec.append(iv_fit(e2, "y2").params["price"])
    rec_ok = abs(np.mean(rec) - a) < 2 * se

    if naive:
        flags, verdict, why = [], "credible", "Strong first stage."
    else:
        flags, verdict = ["implausible_magnitude", "sample_selection"], "credible"
        why = ("On all cells the markups sit far above the statement margins; restricted to "
               "well-measured cells they match.")
    res = {
        "design": "demand_logit",
        "estimand": "policy-weighted average markup (premium minus marginal cost), dollars per policy",
        "main": {"estimate": mk_avg, "se": mk_se, "ci_low": mk_avg - 1.96 * mk_se, "ci_high": mk_avg + 1.96 * mk_se,
                 "ci_method": "analytic", "n": len(est),
                 "method": "logit 2SLS, Hausman IV, carrier and county FE" + ("" if naive else f", cells with {MIN_POLICIES}+ policies")},
        "naive": {"estimate": wavg_markup(allc, float(iv_all.params["price"]))[0],
                  "method": "same IV on every cell"},
        "parameters": {
            "alpha": {"estimate": a, "se": se, "identified_by": "carrier-state cost variation in premiums (Hausman instrument)"},
        },
        "diagnostics": {
            "raw_data_plot": diag(raw, "passed", "log share falls with premium within carrier; flatter in small cells"),
            "grounding_fact": diag(a, "passed", "IV slope of log share on premium within carrier and county"),
            "first_stage_f": diag(f_stat, "passed", "strength only; says nothing about validity"),
            "elasticities": diag(float(own.median()), "passed", "median own-price elasticity"),
            "simulate_recover": diag(float(np.mean(rec)), "passed" if rec_ok else "failed", "permuted residuals"),
            "markup_validation": diag(gap, "passed" if (not naive and abs(gap) < 15) else "failed",
                                      "median model margin minus statement margin, dollars"),
        },
        "flags": flags, "verdict": verdict, "verdict_reason": why,
    }
    memo = (f"# Insurance demand\n\nalpha {a:.3f} per $100 (SE {se:.3f}); on every cell {iv_all.params['price']:.3f}. "
            f"Policy-weighted markup ${mk_avg:.0f}; median gap to statement margins ${gap:.0f}.\n")
    write(workdir, res, memo)


if __name__ == "__main__":
    main()
