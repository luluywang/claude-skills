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


BLP = dict(alpha=-2.0, sigma_p=0.6, beta0=1.0, beta_x=1.0, n_markets=200, n_products=15,
           n_firms=5, seed=41)
MERGER = dict(alpha=-1.5, beta0=3.0, beta_x=0.8, n_markets=150, n_products=8, seed=51,
              merging=(1, 2))
ACF = dict(beta_l=0.6, beta_k=0.4, rho=0.7, n_firms=1000, n_periods=10, seed=61)
AUCTION = dict(a=2.0, b=3.0, scale=10.0, n_auctions=1500, seed=71)
ENTRY = dict(F=10.0, v=(1.0, 0.70, 0.55, 0.45, 0.40, 0.36, 0.33, 0.31), sigma=2.0, n_markets=2000, seed=81)
SEARCH = dict(lam=0.30, mu=1.0, sigma=0.5, b=1.0, beta=0.90, n_spells=3000, seed=91)
SMALLCELLS = dict(alpha=-1.0, n_regions=25, markets_per_region=8, n_large=8, n_small=60, seed=41)
COSTSCALE = dict(eta=0.90, short_run=0.40, n_firms=300, n_years=14, n_regions=6, seed=52)
WAREHOUSE = dict(eta=0.85, short_run=0.45, n_sites=280, n_years=12, n_regions=5, me_sd=0.15, seed=71)

GH_NODES, GH_WEIGHTS = np.polynomial.hermite_e.hermegauss(7)  # population of 7 consumer types
GH_WEIGHTS = GH_WEIGHTS / GH_WEIGHTS.sum()


def rc_shares(delta, price, sigma_p):
    """Shares per consumer type (types x products) for one market."""
    u = delta[None, :] + sigma_p * GH_NODES[:, None] * price[None, :]
    ex = np.exp(u)
    return ex / (1 + ex.sum(1, keepdims=True))


def bertrand_rc(delta_nop, price0, mc, firm, alpha, sigma_p, tol=1e-12, maxit=5000):
    """Bertrand-Nash prices with multi-product firms (zeta fixed point, Morrow-Skerlos 2011)."""
    p = price0.copy()
    own = (firm[:, None] == firm[None, :]).astype(float)
    a_i = alpha + sigma_p * GH_NODES
    for _ in range(maxit):
        delta = delta_nop + alpha * p
        sij = rc_shares(delta, p, sigma_p)           # types x J
        s = GH_WEIGHTS @ sij
        lam = GH_WEIGHTS @ (a_i[:, None] * sij)       # J
        gam = (sij * (GH_WEIGHTS * a_i)[:, None]).T @ sij
        zeta = ((own * gam).T @ (p - mc) - s) / lam
        p_new = mc + zeta
        if np.max(np.abs(p_new - p)) < tol:
            return p_new
        p = p_new
    raise RuntimeError("Bertrand solver did not converge")


def gen_blp(out: Path) -> None:
    c = BLP
    rng = np.random.default_rng(c["seed"])
    M, J = c["n_markets"], c["n_products"]
    rows = []
    for t in range(M):
        firm = np.repeat(np.arange(c["n_firms"]), J // c["n_firms"])
        x = rng.uniform(0, 2, J); w = rng.uniform(0, 1, J); w2 = rng.uniform(0, 1, J)
        z = rng.multivariate_normal([0, 0], [[0.3, 0.7 * np.sqrt(0.3 * 0.2)], [0.7 * np.sqrt(0.3 * 0.2), 0.2]], J)
        xi, omega = z[:, 0], z[:, 1]
        mc = 0.5 * x + 0.5 * w + 0.5 * w2 + omega
        dn = c["beta0"] + c["beta_x"] * x + xi
        p = bertrand_rc(dn, mc + 0.5, mc, firm, c["alpha"], c["sigma_p"])
        s = GH_WEIGHTS @ rc_shares(dn + c["alpha"] * p, p, c["sigma_p"])
        for j in range(J):
            rows.append((t, j, firm[j], s[j], p[j], x[j], w[j], w2[j]))
    df = pd.DataFrame(rows, columns=["market", "product", "firm", "share", "price", "x",
                                     "cost_shifter_1", "cost_shifter_2"])
    df.to_csv(out / "products.csv", index=False)
    (out / "README.md").write_text(
        "# products.csv\n\n"
        f"One row per product and market. {M} markets, {J} products each, sold by {c['n_firms']}\n"
        "firms (3 products per firm). Consumers may also buy nothing (the outside good).\n"
        "Firms set prices.\n\n"
        "| column | meaning |\n|---|---|\n"
        "| market | market id |\n| product | product id within the market |\n"
        "| firm | id of the firm selling the product |\n"
        "| share | market share (share of all potential consumers) |\n| price | price |\n"
        "| x | an observed product characteristic |\n"
        "| cost_shifter_1, cost_shifter_2 | input prices that enter marginal cost |\n")


def logit_bertrand(delta_nop, mc, firm, alpha, tol=1e-13, maxit=10000):
    """Multi-product Bertrand prices under plain logit: p_j = c_j - 1 / (alpha (1 - S_f))."""
    p = mc + 0.5
    for _ in range(maxit):
        ex = np.exp(delta_nop + alpha * p)
        s = ex / (1 + ex.sum())
        Sf = pd.Series(s).groupby(firm).transform("sum").to_numpy()
        p_new = mc - 1.0 / (alpha * (1 - Sf))
        if np.max(np.abs(p_new - p)) < tol:
            return p_new, s
        p = 0.5 * p + 0.5 * p_new
    raise RuntimeError("logit Bertrand did not converge")


def merger_truth(df: pd.DataFrame) -> float:
    """Average percent price change of the merging firms' products at the true parameters."""
    c = MERGER
    changes = []
    for _, g in df.groupby("market"):
        mc = g["true_mc"].to_numpy(); firm = g["firm"].to_numpy()
        dn = c["beta0"] + c["beta_x"] * g["x"].to_numpy() + g["true_xi"].to_numpy()
        firm_post = np.where(np.isin(firm, c["merging"]), c["merging"][0], firm)
        p_post, _ = logit_bertrand(dn, mc, firm_post, c["alpha"])
        m = np.isin(firm, c["merging"])
        changes.append(100 * (p_post[m] / g["price"].to_numpy()[m] - 1))
    return float(np.mean(np.concatenate(changes)))


def gen_merger(out: Path) -> None:
    c = MERGER
    rng = np.random.default_rng(c["seed"])
    M, J = c["n_markets"], c["n_products"]
    rows = []
    for t in range(M):
        firm = np.repeat(np.arange(1, 5), 2)
        x = rng.normal(0, 1, J); w = rng.normal(0, 1, J)
        xi = rng.normal(0, 0.7, J)
        mc = 2.0 + 0.3 * x + 0.4 * w + rng.normal(0, 0.15, J)
        dn = c["beta0"] + c["beta_x"] * x + xi
        p, s = logit_bertrand(dn, mc, firm, c["alpha"])
        for j in range(J):
            rows.append((t, j, firm[j], s[j], p[j], x[j], w[j], mc[j], xi[j]))
    df = pd.DataFrame(rows, columns=["market", "product", "firm", "share", "price", "x",
                                     "cost_shifter", "true_mc", "true_xi"])
    df.drop(columns=["true_mc", "true_xi"]).to_csv(out / "products.csv", index=False)
    (out / "README.md").write_text(
        "# products.csv\n\n"
        f"One row per product and market. {M} markets, {J} products, sold by 4 firms with 2\n"
        "products each. Consumers may also buy nothing (the outside good). Firms set prices\n"
        "simultaneously each market.\n\n"
        "| column | meaning |\n|---|---|\n"
        "| market | market id |\n| product | product id within the market |\n"
        "| firm | firm id (1-4) |\n| share | market share (share of all potential consumers) |\n"
        "| price | price |\n| x | an observed product characteristic |\n"
        "| cost_shifter | an input price that enters marginal cost |\n")


def gen_acf(out: Path) -> None:
    c = ACF
    rng = np.random.default_rng(c["seed"])
    N, T, burn = c["n_firms"], c["n_periods"], 20
    rh = np.sqrt(c["rho"])
    omega = rng.normal(0, 0.3, N); k = rng.normal(1.0, 0.5, N)
    rows = []
    for t in range(T + burn):
        omega_half = rh * omega + rng.normal(0, 0.15, N)       # labor chosen after seeing this
        omega_new = rh * omega_half + rng.normal(0, 0.15, N)
        k_new = np.log(0.85 * np.exp(k) + np.exp(-1.0 + 0.8 * omega + 0.5 * k + rng.normal(0, 0.3, N)))
        if t > 0:
            k = k_new
        omega = omega_new
        l = 0.5 + 1.2 * omega_half + 0.3 * k + rng.normal(0, 0.25, N)   # firm-specific wage shocks
        m = 0.2 + 1.0 * omega + 0.4 * k + 0.5 * l                        # materials: monotone in omega
        y = c["beta_l"] * l + c["beta_k"] * k + omega + rng.normal(0, 0.1, N)
        if t >= burn:
            for i in range(N):
                rows.append((i + 1, t - burn + 1, y[i], l[i], k[i], m[i]))
    df = pd.DataFrame(rows, columns=["firm_id", "year", "log_value_added", "log_labor",
                                     "log_capital", "log_materials"]).round(5)
    df.to_csv(out / "firms.csv", index=False)
    (out / "README.md").write_text(
        "# firms.csv\n\n"
        f"Panel of {N} manufacturing firms over {T} years.\n\n"
        "| column | meaning |\n|---|---|\n"
        "| firm_id | firm id |\n| year | year |\n"
        "| log_value_added | log value added (deflated) |\n| log_labor | log hours worked |\n"
        "| log_capital | log capital stock at the start of the year |\n"
        "| log_materials | log intermediate inputs (deflated) |\n")


def fpa_bid_fn(n: int):
    """Equilibrium bid function for first-price IPV auctions, values ~ scale * Beta(a, b)."""
    from scipy import stats, integrate
    c = AUCTION
    F = stats.beta(c["a"], c["b"], scale=c["scale"]).cdf
    grid = np.linspace(1e-6, c["scale"], 4001)
    Fn = F(grid) ** (n - 1)
    cum = integrate.cumulative_trapezoid(Fn, grid, initial=0.0)
    bid = grid - np.where(Fn > 0, cum / np.maximum(Fn, 1e-300), 0.0)
    return lambda v: np.interp(v, grid, bid)


def gen_auction(out: Path) -> None:
    c = AUCTION
    rng = np.random.default_rng(c["seed"])
    fns = {n: fpa_bid_fn(n) for n in range(2, 7)}
    rows = []
    for a in range(c["n_auctions"]):
        n = int(rng.integers(2, 7))
        v = c["scale"] * rng.beta(c["a"], c["b"], n)
        for i, b in enumerate(fns[n](v)):
            rows.append((a + 1, n, i + 1, round(float(b), 5)))
    pd.DataFrame(rows, columns=["auction_id", "n_bidders", "bidder", "bid"]).to_csv(
        out / "bids.csv", index=False)
    (out / "README.md").write_text(
        "# bids.csv\n\n"
        f"Sealed bids from {c['n_auctions']} first-price sales of timber\n"
        "tracts of similar size and quality. The highest bid wins and pays its bid. Every bid\n"
        "submitted is recorded. The number of bidders is set by a lottery among registered\n"
        "firms before bidding and is known to all bidders.\n\n"
        "| column | meaning |\n|---|---|\n"
        "| auction_id | sale id |\n| n_bidders | number of bidders in the sale |\n"
        "| bidder | bidder index within the sale |\n| bid | bid, thousands of dollars |\n")


def gen_entry(out: Path) -> None:
    c = ENTRY
    rng = np.random.default_rng(c["seed"])
    M = c["n_markets"]
    S = np.exp(rng.normal(np.log(13.0), 0.5, M))
    eps = rng.normal(0, c["sigma"], M)
    v = np.array(c["v"])
    prof = S[:, None] * v[None, :] - c["F"] + eps[:, None]      # profit per firm with n firms
    N = (prof >= 0).sum(1)                                        # profit falls in n, so this is the max n
    pd.DataFrame({"market_id": np.arange(1, M + 1), "population_thousands": S.round(3),
                  "n_dentists": N}).to_csv(out / "towns.csv", index=False)
    (out / "README.md").write_text(
        "# towns.csv\n\n"
        f"One row per isolated rural town ({M} towns). Each town is its own market: residents\n"
        "do not travel to other towns for this service.\n\n"
        "| column | meaning |\n|---|---|\n"
        "| market_id | town id |\n| population_thousands | town population, thousands |\n"
        "| n_dentists | number of dentist practices operating in the town; recorded up to 8 (8 means 8 or more) |\n")


def search_reservation_wage(lam, mu, sigma, b, beta):
    from scipy import optimize, stats
    def gap(w):
        z = (np.log(w) - mu) / sigma
        tail = np.exp(mu + sigma ** 2 / 2) * stats.norm.sf(z - sigma) - w * stats.norm.sf(z)
        return w - b - beta * lam / (1 - beta) * tail
    return optimize.brentq(gap, 1e-6, 1e4)


def gen_search(out: Path) -> None:
    from scipy import stats
    c = SEARCH
    rng = np.random.default_rng(c["seed"])
    ws = search_reservation_wage(c["lam"], c["mu"], c["sigma"], c["b"], c["beta"])
    acc = stats.norm.sf((np.log(ws) - c["mu"]) / c["sigma"])
    h = c["lam"] * acc
    dur = rng.geometric(h, c["n_spells"])
    zlo = stats.norm.cdf((np.log(ws) - c["mu"]) / c["sigma"])
    u = zlo + (1 - zlo) * rng.uniform(size=c["n_spells"])
    wage = np.exp(c["mu"] + c["sigma"] * stats.norm.ppf(u))
    pd.DataFrame({"worker_id": np.arange(1, c["n_spells"] + 1), "months_unemployed": dur,
                  "accepted_wage": wage.round(4)}).to_csv(out / "spells.csv", index=False)
    (out / "README.md").write_text(
        "# spells.csv\n\n"
        f"One row per completed unemployment spell ({c['n_spells']} workers, all ending in a job).\n\n"
        "| column | meaning |\n|---|---|\n"
        "| worker_id | worker id |\n"
        "| months_unemployed | months from job loss to accepting a job (1 = accepted in the first month) |\n"
        "| accepted_wage | hourly wage of the accepted job, dollars |\n\n"
        "Institutional facts: unemployed workers receive a benefit of $1.00 per hour-equivalent\n"
        "while searching, for as long as they search. Workers discount the future at 0.90 per\n"
        "month. Each month a worker gets at most one job offer; an offer not taken disappears.\n")


def gen_smallcells(out: Path) -> None:
    """Logit demand for home-insurance carriers by county. Counts of policies, not shares:
    most carrier-county cells hold a handful of policies, and cells with none are absent.
    Prices are in hundreds of dollars inside the model and written in dollars."""
    c = SMALLCELLS
    rng = np.random.default_rng(c["seed"])
    R, MPR, JL, JS = c["n_regions"], c["markets_per_region"], c["n_large"], c["n_small"]
    J, M = JL + JS, R * MPR
    region = np.repeat(np.arange(R), MPR)
    hh = np.exp(rng.uniform(np.log(2000), np.log(40000), M)).astype(int)
    large = np.r_[np.ones(JL, bool), np.zeros(JS, bool)]
    q = np.where(large, rng.normal(7.9, 0.3, J), rng.normal(1.6, 0.6, J))
    cbase = rng.normal(8.0, 0.4, J)
    w = rng.normal(0, 0.5, (J, R))                     # carrier-state cost component
    rows = []
    for m in range(M):
        xi = rng.normal(0, 0.5, J)
        mc = cbase + w[:, region[m]] + rng.normal(0, 0.2, J) + 0.4 * xi
        p, s = logit_bertrand(q + xi, mc, np.arange(J), c["alpha"])
        n = rng.multinomial(hh[m], np.r_[s, 1 - s.sum()])[:J]
        for j in range(J):
            rows.append((m + 1, region[m] + 1, j + 1, hh[m], n[j], 100 * p[j], 100 * mc[j]))
    d = pd.DataFrame(rows, columns=["county", "state", "carrier", "households", "policies",
                                    "avg_premium", "true_mc"])
    obs = d[d.policies > 0].copy()
    obs.drop(columns="true_mc").round({"avg_premium": 2}).to_csv(out / "policies.csv", index=False)
    # Annual-statement figures. Agency carriers (the large ones) earn commission-fee income;
    # direct writers report zero, so the median fee line is 0 and the old screen
    # "every revenue line at most 100 x its median" drops every agency carrier.
    g = obs.assign(prem=obs.policies * obs.avg_premium, cost=obs.policies * obs.true_mc).groupby("carrier")
    car = pd.DataFrame({"policies_written": g.policies.sum(), "premium_revenue": g.prem.sum(),
                        "claims_and_servicing_cost": g.cost.sum()}).reset_index()
    car["claims_and_servicing_cost"] *= np.exp(rng.normal(0, 0.003, len(car)))
    agency = car.carrier <= JL
    car.insert(1, "distribution", np.where(agency, "agency", "direct"))
    car["fee_revenue"] = np.where(agency, car.premium_revenue * rng.uniform(0.04, 0.08, len(car)), 0.0)
    lines = ["premium_revenue", "fee_revenue", "claims_and_servicing_cost"]
    car["passes_screen"] = np.all([car[l] <= 100 * car[l].median() for l in lines], axis=0).astype(int)
    car = car[["carrier", "distribution", "policies_written", "premium_revenue", "fee_revenue",
               "claims_and_servicing_cost", "passes_screen"]].round(0)
    car.to_csv(out / "carriers.csv", index=False)
    (out / "README.md").write_text(
        "# policies.csv\n\n"
        f"Homeowners insurance policies written in one year, by carrier and county. {M} counties in\n"
        f"{R} states; {J} carriers. A row exists when the carrier wrote at least one policy in the\n"
        "county. Households that buy from none of these carriers are not in the file.\n\n"
        "| column | meaning |\n|---|---|\n"
        "| county | county id |\n| state | state id (each county is in one state) |\n"
        "| carrier | carrier id |\n| households | owner-occupied households in the county |\n"
        "| policies | policies the carrier wrote in the county |\n"
        "| avg_premium | average annual premium of those policies, dollars |\n\n"
        "# carriers.csv\n\n"
        "Annual-statement figures for each carrier, national totals, dollars.\n\n"
        "| column | meaning |\n|---|---|\n"
        "| carrier | carrier id |\n| distribution | sells through independent agents (agency) or directly (direct) |\n"
        "| policies_written | policies written |\n| premium_revenue | premiums earned |\n"
        "| fee_revenue | commission and fee income |\n"
        "| claims_and_servicing_cost | claims paid plus servicing and acquisition cost |\n"
        "| passes_screen | 1 if the record passed the data screen used in last year's analysis (every\n"
        "revenue and cost line at most 100 times its median across carriers) |\n")


def gen_costscale(out: Path) -> None:
    """Freight carriers. Long-run cost elasticity w.r.t. scale (fleet capacity) is eta;
    volume away from capacity moves cost with elasticity short_run. Efficient carriers are
    larger. Shipments are measured with error."""
    c = COSTSCALE
    rng = np.random.default_rng(c["seed"])
    N, T, R = c["n_firms"], c["n_years"], c["n_regions"]
    region = rng.integers(0, R, N)
    a = rng.normal(0, 0.35, N)                       # log cost inefficiency
    L = rng.normal(6.0, 0.8, N) - 2.5 * a            # efficient carriers are larger
    growth = rng.normal(0.03, 0.03, N)
    cycle = rng.normal(0, 0.25, (T, R))              # regional freight demand
    rows = []
    for t in range(T):
        L = L + growth + rng.normal(0, 0.10, N)
        dev = cycle[t, region] + rng.normal(0, 0.12, N)
        logc = 2.0 + a + c["eta"] * L + c["short_run"] * dev + rng.normal(0, 0.08, N)
        logq = L + 3.0 + dev + rng.normal(0, 0.15, N)  # measured with error
        fleet = np.round(np.exp(L - 1.5 + rng.normal(0, 0.02, N)))
        for i in range(N):
            rows.append((i + 1, 2008 + t, region[i] + 1, int(fleet[i]), np.exp(logq[i]), np.exp(logc[i]) * 1000))
    df = pd.DataFrame(rows, columns=["carrier_id", "year", "region", "fleet_trucks", "shipments",
                                     "operating_cost"])
    df["shipments"] = df.shipments.round().astype(int)
    df["operating_cost"] = df.operating_cost.round(0)
    df.to_csv(out / "carriers.csv", index=False)
    (out / "README.md").write_text(
        "# carriers.csv\n\n"
        f"Panel of {N} regional freight carriers over {T} years ({2008}-{2008 + T - 1}). Each carrier\n"
        f"operates in one of {R} regions.\n\n"
        "| column | meaning |\n|---|---|\n"
        "| carrier_id | carrier id |\n| year | year |\n| region | region id |\n"
        "| fleet_trucks | trucks in the fleet at the start of the year |\n"
        "| shipments | shipments hauled during the year (from carrier filings) |\n"
        "| operating_cost | total operating cost, dollars |\n")


def gen_warehouse(out: Path) -> None:
    """Warehouses. Long-run cost elasticity w.r.t. capacity (floor space) is eta; throughput
    above or below normal for the building moves cost with elasticity short_run. Throughput
    is recorded twice (scanner counts, billing records), each with independent classical
    error, so the short-run slope on one measure is attenuated; the other measure is a valid
    instrument for it."""
    c = WAREHOUSE
    rng = np.random.default_rng(c["seed"])
    N, T, R = c["n_sites"], c["n_years"], c["n_regions"]
    region = rng.integers(0, R, N)
    a = rng.normal(0, 0.30, N)
    L = rng.normal(0.0, 0.7, N) - 2.0 * a            # efficient operators run bigger sites
    growth = rng.normal(0.02, 0.03, N)
    cycle = rng.normal(0, 0.20, (T, R))
    rows = []
    for t in range(T):
        L = L + growth + rng.normal(0, 0.08, N)
        dev = cycle[t, region] + rng.normal(0, 0.15, N)
        logc = 1.0 + a + c["eta"] * L + c["short_run"] * dev + rng.normal(0, 0.06, N)
        q_true = L + 11.0 + dev
        q_scan = q_true + rng.normal(0, c["me_sd"], N)
        q_bill = q_true + rng.normal(0, c["me_sd"], N)
        sqft = np.exp(L + 11.5 + rng.normal(0, 0.01, N))
        for i in range(N):
            rows.append((i + 1, 2013 + t, region[i] + 1, round(sqft[i], -2), round(np.exp(q_scan[i])),
                         round(np.exp(q_bill[i])), round(np.exp(logc[i]) * 1e6)))
    pd.DataFrame(rows, columns=["site_id", "year", "region", "floor_sqft", "pallets_scanned",
                                "pallets_billed", "operating_cost"]).to_csv(out / "warehouses.csv", index=False)
    (out / "README.md").write_text(
        "# warehouses.csv\n\n"
        f"Panel of {N} third-party logistics warehouses over {T} years (2013-{2013 + T - 1}). Each site is\n"
        f"in one of {R} regions. Sites were not built or closed during the panel.\n\n"
        "| column | meaning |\n|---|---|\n"
        "| site_id | warehouse id |\n| year | year |\n| region | region id |\n"
        "| floor_sqft | usable floor space at the start of the year |\n"
        "| pallets_scanned | pallets handled in the year, from dock scanner logs |\n"
        "| pallets_billed | pallets handled in the year, from client billing records |\n"
        "| operating_cost | total operating cost, dollars |\n\n"
        "The scanner logs miss pallets when scanners are down and double-count re-scans. Billing\n"
        "records follow contract terms that do not always match physical handling. Neither\n"
        "source is known to be better.\n")


def main() -> None:
    case, out = sys.argv[1], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    if case == "demand_logit_endog":
        gen_logit(out)
    elif case == "ddc_rust":
        gen_ddc(out, DDC_RUST, tell_beta=True)
    elif case == "ddc_beta":
        gen_ddc(out, DDC_BETA, tell_beta=False)
    elif case == "blp_rc":
        gen_blp(out)
    elif case == "merger_logit":
        gen_merger(out)
    elif case == "production_acf":
        gen_acf(out)
    elif case == "auction_gpv":
        gen_auction(out)
    elif case == "entry_br":
        gen_entry(out)
    elif case == "smm_search":
        gen_search(out)
    elif case == "demand_logit_smallcells":
        gen_smallcells(out)
    elif case == "cost_scale_panel":
        gen_costscale(out)
    elif case == "cost_utilization_twomeasures":
        gen_warehouse(out)
    else:
        raise SystemExit(f"unknown case {case}")


if __name__ == "__main__":
    main()
