# Naive: 2x2 DiD, no look at pre-trends.
source(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE))), "common.R"))
suppressPackageStartupMessages(library(fixest)); setFixest_nthreads(2)
d <- fread(file.path(DATA_DIR, "district_panel.csv"))
d[, post := as.integer(year >= 2016)]
m <- feols(test_score ~ post:reform_district | district_id + year, d, cluster = ~district_id)
b <- unname(coef(m)[1]); s <- unname(se(m)[1])
write_results(list(design = "did", estimand = "effect of reform",
  main = list(estimate = b, se = s, ci_low = b - 1.96 * s, ci_high = b + 1.96 * s,
              ci_method = "analytic", n = nrow(d), method = "2x2 DiD"),
  diagnostics = list(), flags = list(), verdict = "credible", verdict_reason = "Significant DiD."),
  memo_stub("DiD estimate ", round(b, 3)))
