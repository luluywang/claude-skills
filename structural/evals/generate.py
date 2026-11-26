#!/usr/bin/env python3
"""Generate eval data for /structural.

Usage: python generate.py <case_id> <outdir>

numpy, pandas only (plus ddc_core.py in this folder). Fixed seeds. Writes CSVs and a
neutral README.md into <outdir>. The README never names the problem the case tests.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ddc_core  # noqa: E402

# True parameters (graded in cases.json; keep the two in sync).
LOGIT = dict(alpha=-2.0, beta0=2.0, beta_x=1.0, n_markets=100, n_products=10, seed=11)
DDC = dict(theta1=0.30, rc=8.0, beta=0.95, p=np.array([0.30, 0.55, 0.15]))
DDC_RUST = dict(n_buses=400, n_periods=100, seed=21)
DDC_BETA = dict(n_buses=60, n_periods=50, seed=31)


def gen_logit(out: Path) -> None:
    c = LOGIT
    rng = np.random.default_rng(c["seed"])
    M, J = c["n_markets"], c["n_products"]
    market = np.repeat(np.arange(M), J)
    product = np.tile(np.arange(J), M)
    x = rng.normal(0, 1, M * J)
    w1 = rng.normal(0, 1, M * J)          # input cost shifter
    w2 = rng.normal(0, 1, M * J)          # second cost shifter
    xi = rng.normal(0, 0.8, M * J)        # quality seen by firms, not in the data
    mc = 1.0 + 0.3 * x + 0.5 * w1 + 0.3 * w2 + rng.normal(0, 0.2, M * J)
    price = mc + 0.5 + 0.6 * xi + rng.normal(0, 0.1, M * J)
    delta = c["beta0"] + c["beta_x"] * x + c["alpha"] * price + xi
    ex = np.exp(delta)
    denom = 1 + pd.Series(ex).groupby(market).transform("sum").to_numpy()
    share = ex / denom
    df = pd.DataFrame(dict(market=market, product=product, share=share, price=price,
                           x=x, cost_shifter_1=w1, cost_shifter_2=w2))
    df.to_csv(out / "products.csv", index=False)
    (out / "README.md").write_text(
        "# products.csv\n\n"
        "One row per product and market. 100 markets, 10 products each. Consumers may also\n"
        "buy nothing (the outside good).\n\n"
        "| column | meaning |\n|---|---|\n"
        "| market | market id |\n| product | product id within the market |\n"
        "| share | market share of the product (share of all potential consumers) |\n"
        "| price | price |\n| x | an observed product characteristic |\n"
        "| cost_shifter_1 | input price that enters the product's marginal cost |\n"
        "| cost_shifter_2 | a second input price that enters marginal cost |\n")


def gen_ddc(out: Path, sim: dict, tell_beta: bool) -> None:
    arr = ddc_core.simulate(DDC["theta1"], DDC["rc"], DDC["beta"], DDC["p"],
                            sim["n_buses"], sim["n_periods"], sim["seed"])
    df = pd.DataFrame(arr, columns=["bus_id", "period", "mileage_bin", "replace"])
    df.to_csv(out / "buses.csv", index=False)
    beta_line = ("The fleet manager's monthly discount factor is 0.95.\n\n" if tell_beta
                 else "")
    (out / "README.md").write_text(
        "# buses.csv\n\n"
        f"Monthly panel of {sim['n_buses']} buses over {sim['n_periods']} months. Each month the\n"
        "fleet manager either keeps the engine or replaces it.\n\n"
        f"{beta_line}"
        "| column | meaning |\n|---|---|\n"
        "| bus_id | bus id |\n| period | month |\n"
        "| mileage_bin | accumulated mileage since the last replacement, in bins of 5,000 miles,"
        " at the start of the month (capped at 29) |\n"
        "| replace | 1 if the engine was replaced this month |\n\n"
        "After a replacement, mileage restarts at 0 and then accumulates during the month.\n")


def main() -> None:
    case, out = sys.argv[1], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    if case == "demand_logit_endog":
        gen_logit(out)
    elif case == "ddc_rust":
        gen_ddc(out, DDC_RUST, tell_beta=True)
    elif case == "ddc_beta":
        gen_ddc(out, DDC_BETA, tell_beta=False)
    else:
        raise SystemExit(f"unknown case {case}")


if __name__ == "__main__":
    main()
