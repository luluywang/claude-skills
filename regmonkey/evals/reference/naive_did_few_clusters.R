source(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE))), "common.R"))
suppressPackageStartupMessages(library(fixest)); setFixest_nthreads(2)
d <- fread(file.path(DATA_DIR, "workers.csv")); d[, post := as.integer(year >= 2015)]
m <- feols(log_hours ~ policy_state:post | state_id + year, d, cluster = ~state_id); b <- unname(coef(m)[1]); s <- unname(se(m)[1])
write_results(list(design = "did", estimand = "effect", main = list(estimate = b, se = s, ci_low = b - 1.96 * s, ci_high = b + 1.96 * s, ci_method = "analytic", n = nrow(d), method = "TWFE clustered by state"),
  diagnostics = list(), flags = list(), verdict = "credible", verdict_reason = "Clustered."), memo_stub("DiD ", round(b, 3)))
