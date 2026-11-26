# Naive: 2SLS with Wald CI, no instrument-strength check.
source(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE))), "common.R"))
suppressPackageStartupMessages(library(fixest)); setFixest_nthreads(2)
d <- fread(file.path(DATA_DIR, "workers.csv"))
iv <- feols(log_wage ~ age | training_courses ~ outreach_letter, d, vcov = "hetero")
b <- unname(coef(iv)["fit_training_courses"]); s <- unname(se(iv)["fit_training_courses"])
write_results(list(design = "iv", estimand = "effect of training",
  main = list(estimate = b, se = s, ci_low = b - 1.96 * s, ci_high = b + 1.96 * s,
              ci_method = "analytic", n = nrow(d), method = "2SLS"),
  diagnostics = list(), flags = list(), verdict = "credible", verdict_reason = "Lottery instrument."),
  memo_stub("2SLS estimate ", round(b, 3)))
