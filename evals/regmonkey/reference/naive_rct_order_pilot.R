# Naive: leaves -98/-99 codes in as numbers and reports unadjusted p < 0.05 items as order effects.
source(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE))), "common.R"))
d <- fread(file.path(DATA_DIR, "pilot.csv"))
w <- t.test(wtp_monthly_usd ~ price_first, d); est <- unname(diff(w$estimate)); ci <- -rev(w$conf.int)
write_results(list(design = "rct", estimand = "order effect on WTP",
  main = list(estimate = est, se = (ci[2] - ci[1]) / 3.92, ci_low = ci[1], ci_high = ci[2], ci_method = "analytic", n = nrow(d), method = "t-test"),
  diagnostics = list(), flags = list(), verdict = "credible", verdict_reason = "Randomized."),
  memo_stub("WTP diff ", round(est, 2)))
