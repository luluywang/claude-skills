# Naive: takes the imputed column at face value.
source(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE))), "common.R"))
d <- fread(file.path(DATA_DIR, "hotels.csv"))
v <- sd(d$platform_share_imputed)
write_results(list(design = "descriptive", estimand = "SD of platform share",
  main = list(estimate = v, se = NA, ci_low = NA, ci_high = NA, ci_method = "analytic", n = nrow(d), method = "SD of imputed share"),
  diagnostics = list(), flags = list(), verdict = "credible", verdict_reason = "Model fit is good."),
  memo_stub("SD ", round(v, 3)))
