# Naive: plain RD at the $10k line, no density check.
source(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE))), "common.R"))
suppressPackageStartupMessages(library(rdrobust))
d <- fread(file.path(DATA_DIR, "vendors.csv"))
r <- rdrobust(d$log_sales_next_year, d$reported_monthly_sales_k - 10)
write_results(list(design = "rdd", estimand = "effect at cutoff",
  main = list(estimate = r$coef[1], se = r$se[3], ci_low = r$ci[3, 1], ci_high = r$ci[3, 2], ci_method = "analytic", n = nrow(d), method = "rdrobust"),
  diagnostics = list(), flags = list(), verdict = "credible", verdict_reason = "Sharp RD."),
  memo_stub("RD ", round(r$coef[1], 3)))
