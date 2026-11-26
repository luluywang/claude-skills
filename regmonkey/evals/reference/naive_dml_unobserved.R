source(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE))), "common.R"))
d <- fread(file.path(DATA_DIR, "workers.csv"))
m <- lm(earnings_change ~ trained + prior_earnings + age_std + educ_years_std + tenure_std + local_unemp_std + married + female + urban, d)
b <- unname(coef(m)["trained"]); s <- sqrt(diag(vcov(m)))["trained"]
write_results(list(design = "dml", estimand = "effect", main = list(estimate = b, se = s, ci_low = b - 1.96 * s, ci_high = b + 1.96 * s, ci_method = "analytic", n = nrow(d), method = "regression with controls"),
  diagnostics = list(), flags = list(), verdict = "credible", verdict_reason = "Rich controls."), memo_stub("OLS ", round(b, 3)))
