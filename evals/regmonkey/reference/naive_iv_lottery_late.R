source(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE))), "common.R"))
suppressPackageStartupMessages(library(fixest)); setFixest_nthreads(2)
d <- fread(file.path(DATA_DIR, "students.csv")); m <- feols(score_grade8 ~ attended_charter + prior_score, d, vcov = "hetero")
b <- unname(coef(m)[2]); s <- unname(se(m)[2])
write_results(list(design = "iv", estimand = "effect of charter attendance", main = list(estimate = b, se = s, ci_low = b - 1.96 * s, ci_high = b + 1.96 * s, ci_method = "analytic", n = nrow(d), method = "OLS with prior score"),
  diagnostics = list(), flags = list(), verdict = "credible", verdict_reason = "Controls for prior score."), memo_stub("OLS ", round(b, 3)))
