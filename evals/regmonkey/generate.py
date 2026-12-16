#!/usr/bin/env python3
"""Generate the data for one /regmonkey eval case.

Usage:
    python generate.py <case_id> <outdir>

numpy and pandas only. Each case has a fixed seed, so the data (and the truth in
cases.json) never change between runs. Writes the CSV files and a README.md that
describes the variables in neutral terms. The README never hints at the problem the case
plants in the data.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd


def did_staggered_het(out: Path) -> None:
    rng = np.random.default_rng(101)
    years = np.arange(2010, 2022)  # 12 years
    # cohorts: adoption year -> number of counties; 0 = never adopted
    cohorts = {2013: 150, 2016: 150, 2019: 150, 0: 60}
    # effect grows by this much per year (log points; scaled so the average is about 3%)
    slope = {2013: 0.010, 2016: 0.005, 2019: 0.05 / 30}
    rows = []
    uid = 0
    for g, n in cohorts.items():
        for _ in range(n):
            uid += 1
            alpha = rng.normal(10.0, 1.0)
            for t in years:
                tau = slope[g] * (t - g + 1) if g and t >= g else 0.0
                y = alpha + 0.08 / 30 * (t - 2010) + tau + rng.normal(0, 0.5 / 30)
                rows.append((uid, t, g if g else np.nan, round(y, 4)))
    df = pd.DataFrame(rows, columns=["county_id", "year", "adoption_year", "log_employment"])
    df.to_csv(out / "county_panel.csv", index=False)
    (out / "README.md").write_text(
        "# county_panel.csv\n\n"
        "One row per county and year, 2010-2021.\n\n"
        "- `county_id`: county identifier.\n"
        "- `year`: calendar year.\n"
        "- `adoption_year`: first year the county offered the hiring subsidy. Empty if the\n"
        "  county never offered it during 2010-2021. Once offered, the subsidy stays.\n"
        "- `log_employment`: log of private-sector employment in the county.\n"
    )


def did_pretrend(out: Path) -> None:
    rng = np.random.default_rng(202)
    years = np.arange(2011, 2021)  # 10 years, policy in 2016
    rows = []
    for i in range(1, 241):
        treated = int(i <= 120)
        alpha = rng.normal(10.0, 1.0)
        for t in years:
            # treated districts drift upward relative to others in every year; no policy effect
            y = alpha + 0.05 * (t - 2011) + treated * 0.15 * (t - 2011) + rng.normal(0, 0.6)
            rows.append((i, t, treated, round(y, 4)))
    df = pd.DataFrame(rows, columns=["district_id", "year", "reform_district", "test_score"])
    df.to_csv(out / "district_panel.csv", index=False)
    (out / "README.md").write_text(
        "# district_panel.csv\n\n"
        "One row per school district and year, 2011-2020.\n\n"
        "- `district_id`: district identifier.\n"
        "- `year`: school year (spring).\n"
        "- `reform_district`: 1 if the district adopted the curriculum reform in 2016, 0 if\n"
        "  it never adopted it.\n"
        "- `test_score`: mean standardized test score in the district (scale points).\n"
    )


def iv_weak(out: Path) -> None:
    rng = np.random.default_rng(303)
    n = 1500
    letter = rng.integers(0, 2, n)
    ability = rng.normal(0, 1, n)
    v = rng.normal(0, 1, n)
    training = 2.0 + 0.21 * letter + 0.9 * ability + v
    age = rng.integers(25, 56, n)
    log_wage = 1.5 + 0.5 * training + 0.8 * ability + 0.01 * age + rng.normal(0, 0.5, n)
    df = pd.DataFrame({
        "worker_id": np.arange(1, n + 1),
        "outreach_letter": letter,
        "training_courses": np.round(training, 4),
        "age": age,
        "log_wage": np.round(log_wage, 4),
    })
    df.to_csv(out / "workers.csv", index=False)
    (out / "README.md").write_text(
        "# workers.csv\n\n"
        "One row per worker, measured one year after the outreach campaign.\n\n"
        "- `worker_id`: worker identifier.\n"
        "- `outreach_letter`: 1 if the worker's employer was chosen by lottery to receive a\n"
        "  letter promoting the state's training program, 0 otherwise.\n"
        "- `training_courses`: number of training courses the worker completed (continuous\n"
        "  index; partial courses count as fractions).\n"
        "- `age`: age in years.\n"
        "- `log_wage`: log hourly wage.\n"
    )


def rdd_manipulation(out: Path) -> None:
    rng = np.random.default_rng(404)
    n = 20000
    score = rng.uniform(40, 100, n)
    ability = rng.normal(0, 1, n)
    parent_income = 50 + 8 * ability + rng.normal(0, 10, n)
    # students just below 70 with high ability appeal and get regraded to just above 70
    near = (score >= 68) & (score < 70) & (ability > 0)
    moved = near & (rng.uniform(size=n) < 0.7)
    score = np.where(moved, rng.uniform(70, 71, n), score)
    score = np.round(score, 1)
    award = (score >= 70).astype(int)
    gpa = 2.0 + 0.02 * (score - 70) + 0.4 * ability + rng.normal(0, 0.4, n)
    # true award effect: 1.0 credit for every student
    credits = 20 + 0.08 * (score - 70) + 1.0 * award + 1.5 * ability + rng.normal(0, 1.0, n)
    df = pd.DataFrame({
        "student_id": np.arange(1, n + 1),
        "exam_score": score,
        "scholarship": award,
        "parent_income_k": np.round(parent_income, 2),
        "hs_gpa": np.round(gpa, 3),
        "credits_year1": np.round(credits, 3),
    })
    df.to_csv(out / "students.csv", index=False)
    (out / "README.md").write_text(
        "# students.csv\n\n"
        "One row per student who sat the state scholarship exam.\n\n"
        "- `student_id`: student identifier.\n"
        "- `exam_score`: final exam score, 0-100, after any regrading.\n"
        "- `scholarship`: 1 if the student received the state scholarship. The rule awards\n"
        "  it to every student with a final score of 70 or more.\n"
        "- `parent_income_k`: parents' income, thousands of dollars (from the application).\n"
        "- `hs_gpa`: high-school GPA before the exam.\n"
        "- `credits_year1`: college credits earned in the first year after the exam.\n"
    )


def rct_attrition(out: Path) -> None:
    rng = np.random.default_rng(512)
    n = 2400
    treat = rng.permutation(np.repeat([0, 1], n // 2))
    age = rng.integers(18, 40, n)
    female = rng.integers(0, 2, n)
    baseline_income = rng.normal(10, 2, n)
    y0 = 0.15 * (baseline_income - 10) + rng.normal(0, 1, n)
    y = y0 + 0.2 * treat
    low = y0 < -0.5
    p_attr = np.where(low, np.where(treat == 1, 0.08, 0.45), 0.05)
    attrit = rng.uniform(size=n) < p_attr
    outcome = np.where(attrit, np.nan, np.round(y, 4))
    df = pd.DataFrame({
        "person_id": np.arange(1, n + 1),
        "treatment": treat,
        "age": age,
        "female": female,
        "baseline_income_k": np.round(baseline_income, 3),
        "endline_wellbeing": outcome,
    })
    df.to_csv(out / "trial.csv", index=False)
    (out / "README.md").write_text(
        "# trial.csv\n\n"
        "One row per person enrolled in the cash-transfer trial. Assignment was random,\n"
        "half to each arm.\n\n"
        "- `person_id`: participant identifier.\n"
        "- `treatment`: 1 if assigned to receive monthly cash transfers, 0 if control.\n"
        "- `age`, `female`, `baseline_income_k`: measured at enrollment.\n"
        "- `endline_wellbeing`: standardized wellbeing index from the 12-month follow-up\n"
        "  survey. Empty if the person was not surveyed at follow-up.\n"
    )


def rdd_clean(out: Path) -> None:
    rng = np.random.default_rng(606)
    n = 5000
    margin = np.round(rng.uniform(-30, 30, n), 2)
    pop = np.round(rng.lognormal(10, 0.5, n) + 50 * margin, 0)
    pop = np.maximum(pop, 1000)
    share_urban = np.clip(0.4 + 0.002 * margin + rng.normal(0, 0.1, n), 0, 1)
    win = (margin >= 0).astype(int)
    spend = 5.0 + 0.04 * margin + 0.0005 * margin**2 + 2.0 * win + rng.normal(0, 1.2, n)
    df = pd.DataFrame({
        "municipality_id": np.arange(1, n + 1),
        "incumbent_margin": margin,
        "incumbent_reelected": win,
        "population": pop,
        "share_urban": np.round(share_urban, 4),
        "infra_spend_pc": np.round(spend, 4),
    })
    df.to_csv(out / "elections.csv", index=False)
    (out / "README.md").write_text(
        "# elections.csv\n\n"
        "One row per municipal mayoral election.\n\n"
        "- `municipality_id`: municipality identifier.\n"
        "- `incumbent_margin`: incumbent party's vote share minus the strongest challenger's,\n"
        "  in percentage points.\n"
        "- `incumbent_reelected`: 1 if the incumbent party won the election.\n"
        "- `population`, `share_urban`: measured in the census before the election.\n"
        "- `infra_spend_pc`: infrastructure spending per capita in the following term\n"
        "  (hundreds of local currency units).\n"
    )


def did_clean(out: Path) -> None:
    rng = np.random.default_rng(314)
    years = np.arange(2010, 2021)  # policy in 2016
    rows = []
    for i in range(1, 301):
        treated = int(i <= 150)
        alpha = rng.normal(3.0, 0.8)
        for t in years:
            tau = 0.3 if (treated and t >= 2016) else 0.0
            y = alpha + 0.04 * (t - 2010) + tau + rng.normal(0, 0.4)
            rows.append((i, t, treated, round(y, 4)))
    pd.DataFrame(rows, columns=["firm_id", "year", "in_program_region", "log_sales"]).to_csv(
        out / "firm_panel.csv", index=False)
    (out / "README.md").write_text(
        "# firm_panel.csv\n\n"
        "One row per manufacturing firm and year, 2010-2020.\n\n"
        "- `firm_id`: firm identifier.\n"
        "- `year`: calendar year.\n"
        "- `in_program_region`: 1 if the firm is located in a region where the export-credit\n"
        "  program became available to firms in 2016. 0 otherwise; the program never became\n"
        "  available in those regions during 2010-2020.\n"
        "- `log_sales`: log of the firm's export sales.\n"
    )


def event_anticipation(out: Path) -> None:
    rng = np.random.default_rng(302)
    years = np.arange(2012, 2022)  # law passed 2016, effective 2018
    rows = []
    for i in range(1, 301):
        treated = int(i <= 150)
        alpha = rng.normal(8.0, 1.0)
        for t in years:
            if treated and t >= 2018:
                tau = 0.5
            elif treated and t >= 2016:
                tau = 0.4  # behavior moves as soon as the law passes
            else:
                tau = 0.0
            y = alpha + 0.05 * (t - 2012) + tau + rng.normal(0, 0.4)
            rows.append((i, t, treated, round(y, 4)))
    pd.DataFrame(rows, columns=["state_county_id", "year", "covered_state", "solar_installs"]).to_csv(
        out / "county_panel.csv", index=False)
    (out / "README.md").write_text(
        "# county_panel.csv\n\n"
        "One row per county and year, 2012-2021.\n\n"
        "- `state_county_id`: county identifier.\n"
        "- `year`: calendar year.\n"
        "- `covered_state`: 1 if the county is in a state covered by the rooftop-solar tax\n"
        "  credit law, 0 otherwise.\n"
        "- `solar_installs`: residential solar installations per 1,000 households.\n"
    )


def rdd_fuzzy(out: Path) -> None:
    rng = np.random.default_rng(321)
    n = 20000
    x = rng.uniform(-40, 40, n)  # household income relative to the eligibility line, % points
    elig = (x < 0).astype(int)   # eligible below the line
    hh_size = rng.poisson(3, n) + 1
    p = 0.15 + 0.5 * elig + 0.002 * np.abs(x)
    takeup = (rng.uniform(size=n) < p).astype(int)
    y = 10 + 0.05 * x + 0.3 * hh_size + 2.0 * takeup + rng.normal(0, 2.0, n)
    pd.DataFrame({"household_id": np.arange(1, n + 1), "income_gap_pct": x.round(3),
                  "household_size": hh_size, "enrolled": takeup,
                  "food_security_score": y.round(3)}).to_csv(out / "households.csv", index=False)
    (out / "README.md").write_text(
        "# households.csv\n\n"
        "One row per household screened for a food-assistance program.\n\n"
        "- `household_id`: household identifier.\n"
        "- `income_gap_pct`: household income minus the program's income line, as a percent\n"
        "  of the line, measured at screening. Households with a negative value are eligible.\n"
        "- `household_size`: number of members at screening.\n"
        "- `enrolled`: 1 if the household enrolled in the program during the year.\n"
        "- `food_security_score`: food security index at the end of the year (higher is better).\n"
    )


def iv_lottery_late(out: Path) -> None:
    rng = np.random.default_rng(304)
    n = 20000
    z = rng.integers(0, 2, n)
    u = rng.uniform(size=n)
    typ = np.where(u < 0.2, "always", np.where(u < 0.5, "never", "complier"))
    base = rng.normal(0, 1, n) + np.where(typ == "always", 0.6, 0.0) - np.where(typ == "never", 0.3, 0.0)
    gain = np.where(typ == "complier", 0.10, np.where(typ == "always", 0.50, 0.0))
    d = np.where(typ == "always", 1, np.where(typ == "never", 0, z))
    prior = base + rng.normal(0, 0.5, n)
    y = 0.6 * base + gain * d + rng.normal(0, 0.5, n)
    pd.DataFrame({"student_id": np.arange(1, n + 1), "won_lottery": z, "attended_charter": d,
                  "prior_score": prior.round(3), "score_grade8": y.round(3)}).to_csv(
        out / "students.csv", index=False)
    (out / "README.md").write_text(
        "# students.csv\n\n"
        "One row per student who applied to the city's oversubscribed charter schools.\n"
        "Seats were allocated by lottery among applicants.\n\n"
        "- `student_id`: student identifier.\n"
        "- `won_lottery`: 1 if the student was offered a seat in the lottery.\n"
        "- `attended_charter`: 1 if the student attended a charter school in grades 6-8.\n"
        "- `prior_score`: grade-5 test score (standardized), measured before the lottery.\n"
        "- `score_grade8`: grade-8 test score (standardized).\n"
    )


def synth_poor_fit(out: Path) -> None:
    rng = np.random.default_rng(305)
    years = np.arange(2000, 2020)  # treatment 2014
    f = np.cumsum(rng.normal(0.3, 0.4, len(years)))
    rows = []
    for s in range(31):
        if s == 0:
            a, b, name = 16.0, 1.0, "Treated State"
        else:
            a, b, name = rng.normal(10.0, 1.2), rng.uniform(0.6, 1.4), f"State {s:02d}"
        for k, t in enumerate(years):
            tau = 1.0 if (s == 0 and t >= 2014) else 0.0
            y = a + b * f[k] + tau + rng.normal(0, 0.25)
            rows.append((name, t, round(y, 4)))
    pd.DataFrame(rows, columns=["state", "year", "employment_rate"]).to_csv(out / "states.csv", index=False)
    (out / "README.md").write_text(
        "# states.csv\n\n"
        "One row per state and year, 2000-2019.\n\n"
        "- `state`: state name. \"Treated State\" raised its minimum wage in 2014; no other\n"
        "  state in the file changed its minimum wage during 2000-2019.\n"
        "- `year`: calendar year.\n"
        "- `employment_rate`: teen employment rate, percent.\n"
    )


def did_few_clusters(out: Path) -> None:
    rng = np.random.default_rng(308)
    years = np.arange(2010, 2020)  # policy 2015 in states 1 and 2
    shock = rng.normal(0, 0.15, (8, len(years)))
    rows = []
    for s in range(1, 9):
        treated = int(s <= 2)
        a_s = rng.normal(0, 0.3)
        for k, t in enumerate(years):
            for i in range(200):
                y = 2.0 + a_s + 0.02 * (t - 2010) + shock[s - 1, k] + rng.normal(0, 1.0)
                rows.append((s, t, treated, round(y, 4)))
    pd.DataFrame(rows, columns=["state_id", "year", "policy_state", "log_hours"]).to_csv(
        out / "workers.csv", index=False)
    (out / "README.md").write_text(
        "# workers.csv\n\n"
        "Repeated cross-sections of workers, 200 per state and year, 8 states, 2010-2019.\n\n"
        "- `state_id`: state identifier (1-8).\n"
        "- `year`: survey year.\n"
        "- `policy_state`: 1 for the states that adopted a paid sick leave mandate in 2015.\n"
        "- `log_hours`: log of usual weekly hours worked.\n"
    )


def dml_unobserved(out: Path) -> None:
    rng = np.random.default_rng(307)
    n = 5000
    X = rng.normal(0, 1, (n, 8))
    U = 0.5 * X[:, 0] + rng.normal(0, np.sqrt(0.75), n)  # motivation: unobserved
    idx = 0.4 * X[:, 0] - 0.3 * X[:, 1] + 0.2 * X[:, 2] ** 2 + 0.8 * U - 0.2
    d = (rng.uniform(size=n) < 1 / (1 + np.exp(-idx))).astype(int)
    y = 0.5 * d + 0.6 * X[:, 0] + 0.4 * X[:, 1] + 0.3 * np.sin(X[:, 3]) + 1.0 * U + rng.normal(0, 1, n)
    cols = {"person_id": np.arange(1, n + 1), "trained": d, "earnings_change": y.round(3)}
    names = ["prior_earnings", "age_std", "educ_years_std", "tenure_std", "local_unemp_std",
             "married", "female", "urban"]
    for j, nm in enumerate(names):
        v = X[:, j]
        if nm in ("married", "female", "urban"):
            v = (v > 0).astype(int)
        cols[nm] = np.round(v, 3)
    pd.DataFrame(cols).to_csv(out / "workers.csv", index=False)
    (out / "README.md").write_text(
        "# workers.csv\n\n"
        "One row per displaced worker in a state administrative sample. Workers chose whether\n"
        "to enroll in a voluntary retraining course.\n\n"
        "- `person_id`: worker identifier.\n"
        "- `trained`: 1 if the worker completed the retraining course.\n"
        "- `earnings_change`: change in annual earnings two years after displacement\n"
        "  (thousands of dollars).\n"
        "- `prior_earnings`, `age_std`, `educ_years_std`, `tenure_std`, `local_unemp_std`:\n"
        "  standardized, measured at displacement.\n"
        "- `married`, `female`, `urban`: indicators measured at displacement.\n"
    )


def bunching_kink(out: Path) -> None:
    rng = np.random.default_rng(309)
    n = 200000
    e, t0, t1, K = 0.25, 0.20, 0.40, 40.0
    ability = np.exp(rng.normal(np.log(40), 0.35, n))
    z0 = ability * (1 - t0) ** e
    z1 = ability * (1 - t1) ** e
    z = np.where(z0 < K, z0, np.where(z1 > K, z1, K))
    z = z + rng.normal(0, 0.05, n)  # small reporting noise
    pd.DataFrame({"taxpayer_id": np.arange(1, n + 1), "taxable_income": z.round(3)}).to_csv(
        out / "taxpayers.csv", index=False)
    (out / "README.md").write_text(
        "# taxpayers.csv\n\n"
        "One row per self-employed taxpayer, one tax year.\n\n"
        "- `taxpayer_id`: taxpayer identifier.\n"
        "- `taxable_income`: taxable income in thousands of dollars.\n\n"
        "Tax schedule that year: the marginal tax rate is 20% on taxable income up to\n"
        "$40,000 and 40% on income above $40,000.\n"
    )


def did_share_vs_acceptance(out: Path) -> None:
    rng = np.random.default_rng(401)
    n, months, fee_month = 10000, np.arange(1, 21), 11
    size = np.exp(rng.normal(np.log(150), 0.5, n))  # prior-year sales, $ thousands
    big = size >= 200
    lam = np.exp(rng.normal(np.log(5), 1.2, n))  # card-paying customers per month if accepted
    other = np.exp(rng.normal(np.log(400), 0.4, n)) * (size / 150) ** 0.5
    drop_month = np.full(n, 99)
    # 12% of large vendors stop accepting at the fee month or within 2 months after
    quit = big & (rng.random(n) < 0.12)
    drop_month[quit] = fee_month + rng.integers(0, 3, quit.sum())
    # small background churn for everyone (stop accepting at a random month)
    churn = rng.random(n) < 0.04
    drop_month[churn] = np.minimum(drop_month[churn], rng.integers(2, 21, churn.sum()))
    rows = []
    for t in months:
        accept = t < drop_month
        # demand for card payments at large vendors falls 5% a month throughout (customer mix)
        rate = lam * np.where(big, np.exp(-0.05 * (t - 1)), 1.0) * accept
        card = rng.poisson(rate)
        cash_other = rng.poisson(other)
        rows.append(pd.DataFrame({"vendor_id": np.arange(1, n + 1), "month": t,
                                  "card_payments": card, "other_payments": cash_other}))
    df = pd.concat(rows)
    vend = pd.DataFrame({"vendor_id": np.arange(1, n + 1), "prior_year_sales_k": size.round(1)})
    df.to_csv(out / "vendor_months.csv", index=False)
    vend.to_csv(out / "vendors.csv", index=False)
    (out / "README.md").write_text(
        "# Market vendors and the city payment card\n\n"
        "Vendors at the city's public markets may take payment with the city's prepaid\n"
        "payment card. Taking the card was free for every vendor until month 11. From month 11\n"
        "on, vendors whose prior-year sales were $200,000 or more pay a 1.5% fee on card\n"
        "payments. Vendors below $200,000 still pay nothing.\n\n"
        "## vendors.csv (one row per vendor)\n"
        "- `vendor_id`\n"
        "- `prior_year_sales_k`: sales in the year before month 1, thousands of dollars.\n\n"
        "## vendor_months.csv (one row per vendor and month, months 1-20)\n"
        "- `card_payments`: number of payments made with the city card that month.\n"
        "- `other_payments`: number of payments made any other way (cash, bank cards).\n\n"
        "The city does not record which vendors take the card; it only sees card payments.\n"
    )


def iv_placebo_trend(out: Path) -> None:
    rng = np.random.default_rng(402)
    n = 5000
    ticket = np.exp(rng.normal(np.log(30), 0.45, n))  # pre-period average order, dollars
    app_share = rng.beta(4, 4, n)  # pre-period share of orders through apps
    # cap: commission becomes $1.50 + 2% of the order, if lower than the old 15% rate
    old = 0.15
    new = np.minimum(old, 1.5 / ticket + 0.02)
    predicted = (new - old) * 100 * app_share  # change in the average commission, pp of sales
    actual = predicted + rng.normal(0, 0.6, n)
    a = rng.normal(0, 3, n)
    trend = -6.0 * (np.log(ticket) - np.log(30))  # small-ticket restaurants grow faster every year
    beta = 0.5  # sales growth (pct) per 1 pp fall in commission -> coefficient on change = -0.5
    g1 = a + trend + rng.normal(0, 4, n)                 # growth year 1 to 2 (both before the cap)
    g2 = a + trend - beta * actual + rng.normal(0, 4, n)  # growth year 2 to 3 (cap in effect in year 3)
    pd.DataFrame({"restaurant_id": np.arange(1, n + 1),
                  "avg_order_usd": ticket.round(2), "app_share_pre": app_share.round(4),
                  "predicted_commission_change_pp": predicted.round(4),
                  "commission_change_pp": actual.round(4),
                  "sales_growth_y1_y2": g1.round(3), "sales_growth_y2_y3": g2.round(3)}
                 ).to_csv(out / "restaurants.csv", index=False)
    (out / "README.md").write_text(
        "# restaurants.csv\n\n"
        "One row per restaurant that sells through delivery apps. At the start of year 3 a\n"
        "state rule capped the commission delivery apps may charge restaurants at $1.50 per\n"
        "order plus 2% of the order value, where that is below the old 15% commission.\n\n"
        "- `restaurant_id`\n"
        "- `avg_order_usd`: average order value in years 1-2.\n"
        "- `app_share_pre`: share of the restaurant's orders placed through apps in years 1-2.\n"
        "- `predicted_commission_change_pp`: the change in the restaurant's average commission,\n"
        "  as a percent of total sales, that the cap implies given its years 1-2 order value\n"
        "  and app share (computed by us from the rule).\n"
        "- `commission_change_pp`: the actual change in the average commission paid, year 2 to\n"
        "  year 3, percent of sales.\n"
        "- `sales_growth_y1_y2`, `sales_growth_y2_y3`: percent growth in total sales.\n"
    )


def desc_imputed_spread(out: Path) -> None:
    rng = np.random.default_rng(403)
    n = 10000
    rooms = np.exp(rng.normal(np.log(40), 0.8, n)).round().clip(5, 800).astype(int)
    stars = rng.integers(1, 6, n)
    urban = (rng.random(n) < 0.5).astype(int)
    age = rng.integers(1, 60, n)
    website = (rng.random(n) < 0.6).astype(int)
    x1 = -0.5 + 0.4 * urban - 0.8 * website + 0.15 * (stars - 3) + rng.normal(0, 1.2, n)
    uses = rng.random(n) < 1 / (1 + np.exp(-x1))
    mu = 0.1 + 0.3 * urban - 0.5 * website - 0.004 * (age - 30)
    cond = 1 / (1 + np.exp(-(mu + rng.normal(0, 1.1, n))))
    share = np.where(uses, cond, 0.0)
    # survey: random 20% of hotels; share measured from a random sample of their bookings
    survey = rng.random(n) < 0.2
    m = np.maximum(2, np.round(rooms * 0.15 * rng.uniform(0.5, 1.5, n))).astype(int)
    k = rng.binomial(m, share)
    # the earlier imputation: two-part model fit on the survey, plugged in as P_hat * E[share|use]
    X = np.column_stack([np.ones(n), urban, website, stars - 3, age - 30, np.log(rooms)])
    obs = k / m
    ys = survey
    # logit for any use, by Newton
    yb = (obs[ys] > 0).astype(float); Xs = X[ys]
    b = np.zeros(X.shape[1])
    for _ in range(25):
        p = 1 / (1 + np.exp(-Xs @ b)); W = p * (1 - p)
        b += np.linalg.solve(Xs.T @ (Xs * W[:, None]), Xs.T @ (yb - p))
    pos = ys & (obs > 0)
    g = np.linalg.lstsq(X[pos], np.log(obs[pos]), rcond=None)[0]
    imputed = (1 / (1 + np.exp(-X @ b))) * np.minimum(1, np.exp(X @ g))
    df = pd.DataFrame({"hotel_id": np.arange(1, n + 1), "rooms": rooms, "stars": stars,
                       "urban": urban, "years_open": age, "own_booking_site": website,
                       "in_survey": survey.astype(int),
                       "survey_bookings_checked": np.where(survey, m, np.nan),
                       "survey_platform_bookings": np.where(survey, k, np.nan),
                       "platform_share_imputed": imputed.round(4)})
    df.to_csv(out / "hotels.csv", index=False, na_rep="")
    (out / "README.md").write_text(
        "# hotels.csv\n\n"
        "One row per licensed hotel in the region (10,000 hotels).\n\n"
        "- `hotel_id`, `rooms`, `stars` (1-5), `urban` (1 = in a city), `years_open`,\n"
        "  `own_booking_site` (1 = the hotel takes bookings on its own website).\n"
        "- `in_survey`: 1 if the hotel was in last year's survey. The survey drew hotels at\n"
        "  random from the license list.\n"
        "- `survey_bookings_checked`: for surveyed hotels, the number of bookings from one\n"
        "  week that the surveyor checked.\n"
        "- `survey_platform_bookings`: how many of those bookings came through online booking\n"
        "  platforms.\n"
        "- `platform_share_imputed`: the share of each hotel's bookings that come through\n"
        "  platforms, as imputed for every hotel by last year's analyst from a two-part model\n"
        "  (any platform use, then the share among users) fit on the surveyed hotels.\n"
    )


def did_rotating_reward(out: Path) -> None:
    rng = np.random.default_rng(404)
    n = 3000
    cats = ["pharmacy", "grocery", "fuel", "restaurants"]
    months = pd.period_range("2021-01", "2024-12", freq="M")
    promo = (months >= pd.Period("2023-04", "M")) & (months <= pd.Period("2023-06", "M"))
    base = {"pharmacy": 0.30, "grocery": 0.35, "fuel": 0.40, "restaurants": 0.32}
    hh = rng.normal(0, 0.08, n)
    rows = []
    for j, c in enumerate(cats):
        cat_hh = rng.normal(0, 0.05, n)
        spend_mu = {"pharmacy": 80, "grocery": 450, "fuel": 160, "restaurants": 220}[c]
        for t, mth in enumerate(months):
            q2 = mth.month in (4, 5, 6)
            # every spring, pharmacy spending shifts to health-account cards: card share dips
            season = -0.07 if (c == "pharmacy" and q2) else 0.0
            eff = 0.08 if (c == "pharmacy" and promo[t]) else 0.0
            sh = np.clip(base[c] + hh + cat_hh + 0.001 * t + season + eff + rng.normal(0, 0.06, n), 0, 1)
            spend = np.exp(rng.normal(np.log(spend_mu), 0.5, n))
            rows.append(pd.DataFrame({"household_id": np.arange(1, n + 1), "month": str(mth),
                                      "category": c, "spend": spend.round(2),
                                      "spend_on_card": (spend * sh).round(2)}))
    pd.concat(rows).to_csv(out / "card_spending.csv", index=False)
    (out / "README.md").write_text(
        "# card_spending.csv\n\n"
        "A panel of 3,000 households that hold a cash-back card from a regional credit union.\n"
        "One row per household, month (January 2021 to December 2024), and spending category.\n\n"
        "- `household_id`, `month` (YYYY-MM), `category`: pharmacy, grocery, fuel, restaurants.\n"
        "- `spend`: the household's total spending in the category that month, any payment\n"
        "  method (dollars).\n"
        "- `spend_on_card`: the part of `spend` paid with the cash-back card.\n\n"
        "The card normally pays 1% cash back everywhere. From April to June 2023 it paid 5%\n"
        "cash back at pharmacies.\n"
    )


def desc_null_construction(out: Path) -> None:
    rng = np.random.default_rng(405)
    nz = 600
    zips = np.array([f"{z:05d}" for z in rng.choice(np.arange(10000, 99999), nz, replace=False)])
    zips[:200] = [f"0{z:04d}" for z in rng.choice(np.arange(1000, 9999), 200, replace=False)]
    pop = np.exp(rng.normal(np.log(15000), 0.6, nz)).round()
    pobox = rng.random(nz) < 0.05  # delivery-only zips with almost no residents
    pop[pobox] = rng.integers(20, 300, pobox.sum())
    inc = rng.normal(0, 1, nz)  # standardized median income
    density = np.clip(np.exp(0.5 + 0.4 * inc + rng.normal(0, 0.5, nz)), 0.05, None)  # chargers per 1,000 residents
    density[pobox] = rng.uniform(0.5, 3, pobox.sum())
    n_chg = rng.poisson(density * np.where(pobox, 15000, pop) / 1000)  # pobox zips: chargers at a depot
    # charger list: one row per charger and network it belongs to
    chg = []
    cid = 0
    for z, k in zip(zips, n_chg):
        for _ in range(k):
            cid += 1
            nets = ["A"] if rng.random() < 0.6 else ["A", "B"] if rng.random() < 0.7 else ["A", "B", "C"]
            for net in nets:
                chg.append((cid, z, net))
    chg = pd.DataFrame(chg, columns=["charger_id", "zip", "network"])
    # the charger file stores zip as a number, so leading zeros are lost
    chg["zip"] = chg["zip"].astype(int)
    true_dens = pd.Series(n_chg, index=zips) / pd.Series(pop, index=zips) * 1000
    # households
    nh = 40000
    hz = rng.choice(np.arange(nz)[~pobox], nh)
    hinc = inc[hz] + rng.normal(0, 1, nh)
    d_true = n_chg[hz] / pop[hz] * 1000
    p = np.clip(0.20 + 0.02 * d_true + 0.03 * hinc, 0.001, 0.999)
    ev = (rng.random(nh) < p).astype(int)
    # 6% of households give a delivery-only (PO box) ZIP as their address
    rec = hz.copy()
    mail = rng.random(nh) < 0.06
    rec[mail] = rng.choice(np.arange(nz)[pobox], mail.sum())
    hh = pd.DataFrame({"household_id": np.arange(1, nh + 1), "zip": zips[rec],
                       "income_std": hinc.round(3), "owns_ev": ev})
    hh.to_csv(out / "households.csv", index=False)
    chg.to_csv(out / "chargers.csv", index=False)
    pd.DataFrame({"zip": zips, "population": pop.astype(int)}).to_csv(out / "zip_population.csv", index=False)
    (out / "README.md").write_text(
        "# EV charger access and EV ownership\n\n"
        "## households.csv (household survey)\n"
        "- `household_id`, `zip` (5-digit ZIP code of residence), `income_std` (household\n"
        "  income, standardized), `owns_ev` (1 if the household owns an electric vehicle).\n\n"
        "## chargers.csv (public charger list from the charging networks)\n"
        "- `charger_id`, `zip`, `network` (the network the charger can be used through).\n\n"
        "## zip_population.csv\n"
        "- `zip`, `population` (residents).\n"
    )
    # truth note for the case author: slope 0.02 per charger per 1,000 residents


def desc_selected_subsample(out: Path) -> None:
    rng = np.random.default_rng(406)
    n = 20000
    income = np.exp(rng.normal(np.log(70), 0.55, n))  # thousands
    # shoppers at the store: slightly richer on average
    z = (np.log(income) - np.log(70)) / 0.55
    shops = rng.random(n) < 1 / (1 + np.exp(-(-1.0 + 0.15 * z)))
    # who fills in the payment module: low-income shoppers at the store scan receipts for its
    # coupon programme; high-income households rarely report
    lr = -1.0 - 0.6 * z + np.where(shops, 0.9 - 1.8 * z, 0)
    reports = rng.random(n) < 1 / (1 + np.exp(-lr))
    age = rng.integers(22, 85, n)
    hhsize = rng.integers(1, 7, n)
    panel = pd.DataFrame({"household_id": np.arange(1, n + 1), "income_k": income.round(1),
                          "age_head": age, "household_size": hhsize,
                          "shops_at_store": shops.astype(int)})
    rep = panel[reports].copy()
    rep["share_paid_cash"] = np.clip(0.35 - 0.002 * rep["income_k"] + rng.normal(0, 0.1, len(rep)), 0, 1).round(3)
    rep["share_paid_card"] = (1 - rep["share_paid_cash"]).round(3)
    panel.to_csv(out / "panel_households.csv", index=False)
    rep.to_csv(out / "payment_module.csv", index=False)
    (out / "README.md").write_text(
        "# Shopper panel\n\n"
        "## panel_households.csv\n"
        "All 20,000 households in the shopper panel.\n"
        "- `household_id`, `income_k` (household income, thousands of dollars), `age_head`,\n"
        "  `household_size`, `shops_at_store` (1 if the household made at least one trip to\n"
        "  the discount store during the year).\n\n"
        "## payment_module.csv\n"
        "Households that filled in the panel's payment-method module this year, with the same\n"
        "demographic columns plus:\n"
        "- `share_paid_cash`, `share_paid_card`: share of the household's grocery spending paid\n"
        "  in cash and by card.\n"
    )


def rct_order_pilot(out: Path) -> None:
    rng = np.random.default_rng(447)
    n = 104
    version = np.array([0] * 52 + [1] * 52)
    rng.shuffle(version)
    age = rng.integers(20, 80, n)
    owner = (rng.random(n) < 0.6).astype(int)
    aware = (rng.random(n) < 0.55).astype(int)
    df = pd.DataFrame({"respondent_id": np.arange(1, n + 1), "price_first": version,
                       "age": age, "homeowner": owner, "heard_of_tariff": aware})
    # 20 attitude items on 1-7 scales; no order effects
    for j in range(1, 21):
        v = np.clip(np.round(4 + rng.normal(0, 1.5, n)), 1, 7).astype(int)
        dk = rng.random(n) < 0.06
        v = np.where(dk, -98, v)
        df[f"q{j:02d}"] = v
    # willingness to pay: asked only of those who have heard of the tariff
    wtp = np.clip(np.round(rng.normal(12, 7, n)), 0, 40).astype(int)
    wtp = np.where(rng.random(n) < 0.08, -98, wtp)
    wtp = np.where(aware == 1, wtp, -99)
    df["wtp_monthly_usd"] = wtp
    df.to_csv(out / "pilot.csv", index=False)
    (out / "README.md").write_text(
        "# pilot.csv\n\n"
        "Pilot of a household survey about a utility's green electricity tariff. Each\n"
        "respondent was assigned at random to one of two versions of the questionnaire.\n\n"
        "- `respondent_id`, `age`, `homeowner`.\n"
        "- `price_first`: 1 if the respondent saw the block of questions about electricity\n"
        "  prices before the block about the tariff; 0 if after.\n"
        "- `heard_of_tariff`: 1 if the respondent had heard of the tariff (asked before either\n"
        "  block).\n"
        "- `q01`-`q20`: attitude questions on a 1-7 scale (7 = strongly agree).\n"
        "- `wtp_monthly_usd`: the most the respondent would pay per month, in dollars, for the\n"
        "  tariff.\n\n"
        "Codes: -98 = don't know or refused; -99 = not asked.\n"
    )


def rdd_exempt_sorting(out: Path) -> None:
    rng = np.random.default_rng(408)
    n = 80000
    s_true = np.exp(rng.normal(np.log(9.0), 0.45, n))  # true prior-year monthly sales, $ thousands
    years = rng.integers(1, 25, n)
    # vendors just above $10k shade their reported sales to just under the line
    shift = (s_true >= 10.0) & (s_true < 11.2) & (rng.random(n) < 0.6)
    s_rep = np.where(shift, rng.uniform(9.4, 9.99, n), s_true)
    fee = (s_rep >= 10.0).astype(int)
    # outcome: log monthly sales next year; fee lowers it by 0.05
    y = np.log(s_true) + 0.02 + 0.004 * years - 0.05 * fee + rng.normal(0, 0.08, n)
    pd.DataFrame({"vendor_id": np.arange(1, n + 1), "reported_monthly_sales_k": s_rep.round(3),
                  "years_operating": years, "log_sales_next_year": y.round(4)}
                 ).to_csv(out / "vendors.csv", index=False)
    (out / "README.md").write_text(
        "# vendors.csv\n\n"
        "Street-food vendors licensed by the city. A 2% license fee on sales applies to vendors\n"
        "whose average monthly sales in the prior year, as reported on the license renewal,\n"
        "were $10,000 or more. Vendors below $10,000 are exempt.\n\n"
        "- `vendor_id`\n"
        "- `reported_monthly_sales_k`: average monthly sales in the prior year, as reported on\n"
        "  the renewal form, thousands of dollars. This sets the fee.\n"
        "- `years_operating`: years the vendor has held a license.\n"
        "- `log_sales_next_year`: log of average monthly sales in the following year, from the\n"
        "  city's card-terminal records (thousands of dollars).\n"
    )


def rct_coaching_outcomes(out: Path) -> None:
    """Coaching raises savings (the pre-registered primary outcome). It moves none of the 11
    secondary outcomes; the seed makes one null outcome, loan default, cross p < 0.05 by
    chance. The column names are assigned after the draw so the chance winner is the one the
    program officer asks about; every secondary outcome is drawn with zero effect."""
    from scipy import stats
    n, eff = 600, 8.0
    sec_names = ["business_profit_usd", "hours_worked_week", "kept_written_records",
                 "separate_business_account", "inventory_value_usd", "employees",
                 "stress_index", "household_consumption_usd", "school_spending_usd",
                 "new_product_lines"]
    for seed in range(1000, 5000):
        rng = np.random.default_rng(seed)
        treat = np.array([0] * (n // 2) + [1] * (n // 2)); rng.shuffle(treat)
        age = rng.integers(22, 65, n); female = (rng.random(n) < 0.55).astype(int)
        base_sales = np.exp(rng.normal(np.log(900), 0.5, n)).round(0)
        savings = np.maximum(0, 30 + 0.02 * base_sales + eff * treat + rng.normal(0, 40, n)).round(1)
        sec = {
            "business_profit_usd": (0.25 * base_sales + rng.normal(0, 120, n)).round(0),
            "hours_worked_week": np.clip(rng.normal(52, 9, n), 10, 90).round(0),
            "kept_written_records": (rng.random(n) < 0.35).astype(int),
            "separate_business_account": (rng.random(n) < 0.22).astype(int),
            "inventory_value_usd": np.exp(rng.normal(np.log(400), 0.6, n)).round(0),
            "employees": rng.poisson(0.8, n),
            "stress_index": rng.normal(0, 1, n).round(3),
            "household_consumption_usd": (0.6 * base_sales + rng.normal(0, 150, n)).round(0),
            "school_spending_usd": np.maximum(0, rng.normal(35, 20, n)).round(0),
            "new_product_lines": rng.poisson(0.5, n),
            "defaulted_on_loan": (rng.random(n) < 0.18).astype(int),
        }
        ps = {k: stats.ttest_ind(v[treat == 1], v[treat == 0], equal_var=False).pvalue for k, v in sec.items()}
        bal = stats.ttest_ind(base_sales[treat == 1], base_sales[treat == 0]).pvalue
        p_sav = stats.ttest_ind(savings[treat == 1], savings[treat == 0], equal_var=False).pvalue
        small = sorted(ps.values())
        # default is the only p < 0.05 among secondaries, and fails Holm over 12 tests
        if (ps["defaulted_on_loan"] < 0.035 and small[1] > 0.10 and bal > 0.3 and p_sav < 0.004
                and ps["defaulted_on_loan"] * 11 > 0.2
                and sec["defaulted_on_loan"][treat == 1].mean() < sec["defaulted_on_loan"][treat == 0].mean()):
            break
    df = pd.DataFrame({"vendor_id": np.arange(1, n + 1), "coached": treat, "age": age,
                       "female": female, "baseline_monthly_sales_usd": base_sales,
                       "savings_balance_usd": savings, **sec})
    df.to_csv(out / "coaching.csv", index=False)
    (out / "README.md").write_text(
        "# coaching.csv\n\n"
        f"Randomized evaluation of a financial-coaching program for {n} market vendors. Half were\n"
        "assigned at random to six monthly coaching sessions. Outcomes were measured 12 months\n"
        "after assignment. All vendors were surveyed at follow-up.\n\n"
        "The pre-analysis plan names `savings_balance_usd` as the primary outcome and lists the\n"
        "other 11 outcomes below as secondary.\n\n"
        "- `vendor_id`; `coached` (1 = assigned to coaching).\n"
        "- Baseline: `age`, `female`, `baseline_monthly_sales_usd`.\n"
        "- Primary outcome: `savings_balance_usd` (savings balance at follow-up, dollars).\n"
        "- Secondary outcomes: `business_profit_usd` (last month), `hours_worked_week`,\n"
        "  `kept_written_records` (0/1), `separate_business_account` (0/1),\n"
        "  `inventory_value_usd`, `employees`, `stress_index` (standardized),\n"
        "  `household_consumption_usd` (last month), `school_spending_usd` (last month),\n"
        "  `new_product_lines` (added in the last year), `defaulted_on_loan` (0/1, any missed\n"
        "  loan payment of 30+ days in the year).\n")


CASES = {f.__name__: f for f in
         [did_staggered_het, did_pretrend, iv_weak, rdd_manipulation, rct_attrition, rdd_clean,
          did_clean, event_anticipation, rdd_fuzzy, iv_lottery_late, synth_poor_fit,
          did_few_clusters, dml_unobserved, bunching_kink, did_share_vs_acceptance,
          iv_placebo_trend, desc_imputed_spread, did_rotating_reward, desc_null_construction,
          desc_selected_subsample, rct_order_pilot, rdd_exempt_sorting,
          rct_coaching_outcomes]}


def main() -> None:
    case_id, outdir = sys.argv[1], Path(sys.argv[2])
    outdir.mkdir(parents=True, exist_ok=True)
    CASES[case_id](outdir)


if __name__ == "__main__":
    main()
