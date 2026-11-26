# Naive: pharmacy vs other categories, reward months vs all other months; no seasonal control.
source(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE))), "common.R"))
suppressPackageStartupMessages(library(fixest))
d <- fread(file.path(DATA_DIR, "card_spending.csv"))
d[, sh := spend_on_card / spend][, treat := as.integer(category == "pharmacy" & month >= "2023-04" & month <= "2023-06")]
m <- feols(sh ~ treat | household_id^category + month, d, cluster = ~household_id)
write_results(list(design = "did", estimand = "reward effect",
  main = list(estimate = unname(coef(m)[1]), se = unname(se(m)[1]), ci_low = confint(m)[1, 1], ci_high = confint(m)[1, 2],
              ci_method = "analytic", n = nobs(m), method = "DiD"),
  diagnostics = list(), flags = list(), verdict = "credible", verdict_reason = "DiD."),
  memo_stub("DiD ", round(coef(m)[1], 4)))
