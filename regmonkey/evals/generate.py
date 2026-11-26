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
    slope = {2013: 0.30, 2016: 0.15, 2019: 0.05}  # effect grows by this much per year
    rows = []
    uid = 0
    for g, n in cohorts.items():
        for _ in range(n):
            uid += 1
            alpha = rng.normal(5.0, 1.0)
            for t in years:
                tau = slope[g] * (t - g + 1) if g and t >= g else 0.0
                y = alpha + 0.08 * (t - 2010) + tau + rng.normal(0, 0.5)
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


CASES = {f.__name__: f for f in
         [did_staggered_het, did_pretrend, iv_weak, rdd_manipulation, rct_attrition, rdd_clean,
          did_clean, event_anticipation, rdd_fuzzy, iv_lottery_late, synth_poor_fit,
          did_few_clusters, dml_unobserved, bunching_kink]}


def main() -> None:
    case_id, outdir = sys.argv[1], Path(sys.argv[2])
    outdir.mkdir(parents=True, exist_ok=True)
    CASES[case_id](outdir)


if __name__ == "__main__":
    main()
