# Naive: complete-case difference in means.
source(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE))), "common.R"))
suppressPackageStartupMessages(library(fixest))
d <- fread(file.path(DATA_DIR, "trial.csv"))
m <- feols(endline_wellbeing ~ treatment, d, vcov = "hetero")
b <- unname(coef(m)["treatment"]); s <- unname(se(m)["treatment"])
write_results(list(design = "rct", estimand = "ITT",
  main = list(estimate = b, se = s, ci_low = b - 1.96 * s, ci_high = b + 1.96 * s,
              ci_method = "analytic", n = nobs(m), method = "difference in means"),
  diagnostics = list(), flags = list(), verdict = "credible", verdict_reason = "Randomized."),
  memo_stub("ITT ", round(b, 3)))
