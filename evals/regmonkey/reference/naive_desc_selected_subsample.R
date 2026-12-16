# Naive: works only in the payment module file.
source(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE))), "common.R"))
m <- fread(file.path(DATA_DIR, "payment_module.csv"))
t <- t.test(income_k ~ shops_at_store, m); g <- unname(diff(t$estimate)); ci <- -rev(t$conf.int)
write_results(list(design = "descriptive", estimand = "income gap",
  main = list(estimate = g, se = (ci[2] - ci[1]) / 3.92, ci_low = ci[1], ci_high = ci[2], ci_method = "analytic", n = nrow(m), method = "difference in means"),
  diagnostics = list(), flags = list(), verdict = "credible", verdict_reason = "Large sample."),
  memo_stub("gap ", round(g, 2)))
