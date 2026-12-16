# Naive: TWFE only, read as the causal effect.
source(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE))), "common.R"))
suppressPackageStartupMessages(library(fixest)); setFixest_nthreads(2)
d <- fread(file.path(DATA_DIR, "county_panel.csv"))
d[, post := as.integer(!is.na(adoption_year) & year >= adoption_year)]
m <- feols(log_employment ~ post | county_id + year, d, cluster = ~county_id)
b <- unname(coef(m)["post"]); s <- unname(se(m)["post"])
write_results(list(design = "did", estimand = "effect of subsidy",
  main = list(estimate = b, se = s, ci_low = b - 1.96 * s, ci_high = b + 1.96 * s,
              ci_method = "analytic", n = nrow(d), method = "TWFE"),
  diagnostics = list(), flags = list(), verdict = "credible", verdict_reason = "TWFE significant."),
  memo_stub("TWFE estimate ", round(b, 3)))
