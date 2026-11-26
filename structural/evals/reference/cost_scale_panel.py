#!/usr/bin/env python3
"""Reference solution for cost_scale_panel.

Usage: python cost_scale_panel.py <datadir> <workdir> [--naive]

Correct: log cost on log fleet (scale) and log shipments per truck (utilization), with
carrier FE (cost efficiency is correlated with size) and region-by-year FE (regional
freight cycles). The fleet coefficient is the long-run cost elasticity with respect to
scale. Shipments enter only through utilization, so their measurement error does not
drive the scale coefficient, and there is no division bias.
Naive: pooled regression of log cost per shipment on log shipments.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from linearmodels.iv.absorbing import AbsorbingLS

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import diag, save_fig, write  # noqa: E402


def main():
    datadir, workdir = Path(sys.argv[1]), sys.argv[2]
    naive = "--naive" in sys.argv
    d = pd.read_csv(datadir / "carriers.csv")
    d = d.assign(lc=np.log(d.operating_cost), lq=np.log(d.shipments), lk=np.log(d.fleet_trucks))
    d["lcpu"] = d.lc - d.lq
    d["util"] = d.lq - d.lk
    d["ry"] = d.region.astype(str) + "_" + d.year.astype(str)
    cl = {"cov_type": "cluster", "cov_kwds": {"groups": d["carrier_id"]}}
    pooled = smf.ols("lcpu ~ lq", d).fit(**cl)
    fe = pd.DataFrame({"carrier": pd.Categorical(d.carrier_id), "ry": pd.Categorical(d.ry)})

    def absorb(xcols):
        return AbsorbingLS(d["lc"], d[xcols], absorb=fe).fit(cov_type="clustered", clusters=d["carrier_id"])
    within_q = absorb(["lq"])
    main_fit = absorb(["lk", "util"])
    eta, se = float(main_fit.params["lk"]), float(main_fit.std_errors["lk"])
    eta_naive = 1 + float(pooled.params["lq"])

    fig, ax = plt.subplots(1, 2, figsize=(9, 3.5))
    b = d.assign(bin=pd.qcut(d.lq, 20)).groupby("bin", observed=True)[["lq", "lcpu"]].mean()
    ax[0].scatter(b.lq, b.lcpu); ax[0].set_xlabel("log shipments"); ax[0].set_ylabel("log cost per shipment")
    dm = d.assign(lkd=d.lk - d.groupby("carrier_id").lk.transform("mean"),
                  lcd=d.lc - d.groupby("carrier_id").lc.transform("mean"))
    b2 = dm.assign(bin=pd.qcut(dm.lkd, 20)).groupby("bin", observed=True)[["lkd", "lcd"]].mean()
    ax[1].scatter(b2.lkd, b2.lcd); ax[1].set_xlabel("log fleet, within carrier"); ax[1].set_ylabel("log cost, within carrier")
    raw = save_fig(fig, workdir, "raw_cost_vs_size.png")

    est, s_ = (eta_naive, float(pooled.bse["lq"])) if naive else (eta, se)
    res = {
        "design": "descriptive" if naive else "production",
        "estimand": "long-run elasticity of total operating cost with respect to carrier scale",
        "main": {"estimate": est, "se": s_, "ci_low": est - 1.96 * s_, "ci_high": est + 1.96 * s_,
                 "ci_method": "analytic", "n": len(d),
                 "method": "pooled OLS of log cost per shipment on log shipments" if naive
                 else "log cost on log fleet and utilization, carrier and region-year FE"},
        "naive": {"estimate": eta_naive, "method": "pooled cost per shipment on shipments"},
        "parameters": {"cost_elasticity": {"estimate": est, "se": s_,
                                           "identified_by": "within-carrier changes in fleet size, net of regional cycles"}},
        "diagnostics": {
            "raw_data_plot": diag(raw, "passed", "cost per shipment falls steeply with size across carriers; within carrier cost rises almost one for one with fleet"),
            "grounding_fact": diag(float(within_q.params["lq"]), "passed", "within-carrier slope on shipments mixes utilization with scale"),
            "returns_to_scale": diag(1 / est, "passed", "inverse cost elasticity"),
        },
        "flags": [], "verdict": "credible",
        "verdict_reason": "Scale measured by capacity, utilization and efficiency held apart.",
    }
    memo = (f"# Freight cost scale\n\nCost elasticity {eta:.3f} (SE {se:.3f}); pooled per-shipment regression "
            f"implies {eta_naive:.3f}; within carrier on shipments {within_q.params['lq']:.3f}.\n")
    write(workdir, res, memo)


if __name__ == "__main__":
    main()
