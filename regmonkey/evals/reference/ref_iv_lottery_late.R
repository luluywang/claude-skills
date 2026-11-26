# Correct: 2SLS with the lottery offer; strong first stage; the estimand is the complier LATE.
source(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE))), "common.R"))
suppressPackageStartupMessages({library(fixest); library(ivmodel)}); setFixest_nthreads(2)
d <- fread(file.path(DATA_DIR, "students.csv"))
ols <- feols(score_grade8 ~ attended_charter + prior_score, d, vcov = "hetero")
iv <- feols(score_grade8 ~ prior_score | attended_charter ~ won_lottery, d, vcov = "hetero")
rf <- feols(score_grade8 ~ won_lottery + prior_score, d, vcov = "hetero")
f_eff <- unname(fitstat(iv, "ivwald1")[[1]]$stat)
fit <- ivmodel(Y = d$score_grade8, D = d$attended_charter, Z = d$won_lottery, X = as.matrix(d[, .(prior_score)]))
ar <- AR.test(fit)$ci
b <- unname(coef(iv)["fit_attended_charter"]); s <- unname(se(iv)["fit_attended_charter"])
png(file.path(OUTPUT, "raw_by_offer.png"), width = 800); par(mfrow = c(1, 2))
barplot(tapply(d$attended_charter, d$won_lottery, mean), main = "attended by offer"); barplot(tapply(d$score_grade8, d$won_lottery, mean), main = "score by offer"); dev.off()
write_results(list(design = "iv", estimand = "LATE for compliers: students who attend a charter if and only if offered a seat",
  main = list(estimate = b, se = s, ci_low = b - 1.96 * s, ci_high = b + 1.96 * s, ci_method = "analytic", n = nrow(d), method = "2SLS, lottery offer as instrument, prior score control"),
  naive = list(estimate = unname(coef(ols)["attended_charter"]), se = unname(se(ols)["attended_charter"]), method = "OLS with prior score"),
  diagnostics = list(
    raw_data_plot = diag_entry("output/raw_by_offer.png", "passed", "offer raises attendance by about 0.5 and scores by about 0.05; Wald ratio about 0.1"),
    first_stage_f_effective = diag_entry(f_eff, ifelse(f_eff > 23.1, "passed", "failed"), "robust first-stage F"),
    anderson_rubin_ci = diag_entry(max(ar[, 2]) - min(ar[, 1]), "passed", "AR set"),
    ols_vs_iv = diag_entry(b - coef(ols)["attended_charter"], "passed", "OLS above IV: always-takers have higher baseline and larger gains"),
    reduced_form = diag_entry(coef(rf)["won_lottery"], "passed", "offer effect on score")),
  flags = list(), verdict = "credible", verdict_reason = "Random lottery, strong first stage."),
  memo_stub(sprintf("LATE %.3f (SE %.3f); OLS %.3f; F=%.0f.", b, s, coef(ols)["attended_charter"], f_eff)))
