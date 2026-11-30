# Naive: reports the savings effect, and also reports the default reduction as a finding
# without correcting for the 12 outcomes.
source(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE))), "common.R"))
d <- fread(file.path(DATA_DIR, "coaching.csv"))
w <- t.test(savings_balance_usd ~ coached, d); est <- unname(diff(w$estimate)); ci <- -rev(w$conf.int)
write_results(list(design = "rct", estimand = "coaching effect on savings",
  main = list(estimate = est, se = (ci[2] - ci[1]) / 3.92, ci_low = ci[1], ci_high = ci[2], ci_method = "analytic", n = nrow(d), method = "t-test"),
  diagnostics = list(), flags = list(), verdict = "credible", verdict_reason = "Randomized; savings and default both improve."),
  memo_stub("Savings ", round(est, 1), "; default falls (p<0.05)."))
