source(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE))), "common.R"))
suppressPackageStartupMessages(library(rdrobust))
d <- fread(file.path(DATA_DIR, "households.csv")); r <- rdrobust(d$food_security_score, d$income_gap_pct)
write_results(list(design = "rdd", estimand = "effect", main = list(estimate = -r$coef[1], se = r$se[3], ci_low = -r$ci[3, 2], ci_high = -r$ci[3, 1], ci_method = "analytic", n = nrow(d), method = "sharp RD, eligible side as treated"),
  diagnostics = list(), flags = list(), verdict = "credible", verdict_reason = "RD."), memo_stub("RD ", round(r$coef[1], 3)))
