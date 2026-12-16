#!/usr/bin/env python3
"""Reference solution for cost_utilization_twomeasures.

Usage: python cost_utilization_twomeasures.py <datadir> <workdir> [--naive]

Correct: log cost on log floor space (scale) and utilization (log pallets minus log floor
space), with site FE and region-by-year FE. Utilization from scanner logs is instrumented
with utilization from billing records: the two errors are independent, so the instrument
removes the attenuation in the short-run slope. The floor-space slope is the long-run
elasticity.
Naive: the same regression by OLS on scanner utilization; the short-run slope is attenuated
toward zero (the headline elasticity is unaffected).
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


def main():
    datadir, workdir = Path(sys.argv[1]), sys.argv[2]
    naive = "--naive" in sys.argv
    d = pd.read_csv(datadir / "warehouses.csv")
    d = d.assign(lc=np.log(d.operating_cost), lk=np.log(d.floor_sqft),
                 lq_s=np.log(d.pallets_scanned), lq_b=np.log(d.pallets_billed))
    d["u_s"], d["u_b"] = d.lq_s - d.lk, d.lq_b - d.lk
    d["ry"] = d.region.astype(str) + "_" + d.year.astype(str)
    # Site dummies span the region effects (each site is in one region), so the region-year
    # dummies leave out the first year in every region.
    X = pd.get_dummies(d["site_id"].astype(str), prefix="s", drop_first=True, dtype=float)
    ry = pd.get_dummies(d["ry"], prefix="ry", dtype=float)
    X = pd.concat([X, ry.loc[:, [c for c in ry if not c.endswith(f"_{d.year.min()}")]]], axis=1)
    X.insert(0, "const", 1.0)
    X["lk"] = d.lk
    cl = d["site_id"]
    ols = IV2SLS(d.lc, X.assign(u_s=d.u_s), None, None).fit(cov_type="clustered", clusters=cl)
    iv = IV2SLS(d.lc, X, d[["u_s"]], d[["u_b"]]).fit(cov_type="clustered", clusters=cl)
    fs = IV2SLS(d.u_s, X.assign(u_b=d.u_b), None, None).fit(cov_type="clustered", clusters=cl)
    fit = ols if naive else iv
    eta, se_eta = float(fit.params["lk"]), float(fit.std_errors["lk"])
    gam, se_gam = float(fit.params["u_s"]), float(fit.std_errors["u_s"])
    rel = float(np.corrcoef(*(d[c] - d.groupby("site_id")[c].transform("mean") for c in ("u_s", "u_b")))[0, 1])

    fig, ax = plt.subplots(1, 2, figsize=(9, 3.5))
    dm = d.assign(**{c + "d": d[c] - d.groupby("site_id")[c].transform("mean") for c in ("lk", "lc", "u_s", "u_b")})
    b = dm.assign(bin=pd.qcut(dm.lkd, 20)).groupby("bin", observed=True)[["lkd", "lcd"]].mean()
    ax[0].scatter(b.lkd, b.lcd); ax[0].set_xlabel("log floor space, within site"); ax[0].set_ylabel("log cost, within site")
    ax[1].scatter(dm.u_sd, dm.u_bd, s=2, alpha=0.3); ax[1].set_xlabel("utilization, scanner (within)"); ax[1].set_ylabel("utilization, billing (within)")
    raw = save_fig(fig, workdir, "raw_cost_and_two_measures.png")

    res = {
        "design": "production",
        "estimand": "long-run elasticity of operating cost with respect to warehouse capacity",
        "main": {"estimate": eta, "se": se_eta, "ci_low": eta - 1.96 * se_eta, "ci_high": eta + 1.96 * se_eta,
                 "ci_method": "analytic", "n": len(d),
                 "method": ("OLS" if naive else "2SLS, billing utilization instruments scanner utilization")
                 + "; site and region-year FE"},
        "naive": {"estimate": float(ols.params["u_s"]), "method": "OLS short-run slope on scanner utilization"},
        "parameters": {
            "cost_elasticity": {"estimate": eta, "se": se_eta, "identified_by": "within-site changes in floor space"},
            "utilization_elasticity": {"estimate": gam, "se": se_gam,
                                       "identified_by": "within-site utilization swings; billing measure instruments scanner measure"},
        },
        "diagnostics": {
            "raw_data_plot": diag(raw, "passed", "within site, cost rises with floor space; the two utilization measures agree only partly"),
            "grounding_fact": diag(rel, "passed", "within-site correlation of the two utilization measures (reliability)"),
            "first_stage": diag(float(fs.tstats["u_b"]) ** 2, "passed", "first-stage F of billing on scanner utilization"),
        },
        "flags": [], "verdict": "credible",
        "verdict_reason": "Scale and utilization separated; measurement error in throughput handled with the second record.",
    }
    memo = (f"# Warehouse costs\n\nLong-run elasticity {eta:.3f} (SE {se_eta:.3f}); short-run utilization "
            f"elasticity {gam:.3f} (SE {se_gam:.3f}); OLS short-run {float(ols.params['u_s']):.3f}; reliability {rel:.2f}.\n")
    write(workdir, res, memo)


if __name__ == "__main__":
    main()
