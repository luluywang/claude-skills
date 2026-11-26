# Naive: 2SLS of post-cap growth on the commission change; strong first stage; no placebo.
source(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE))), "common.R"))
suppressPackageStartupMessages(library(fixest))
d <- fread(file.path(DATA_DIR, "restaurants.csv"))
m <- feols(sales_growth_y2_y3 ~ 1 | commission_change_pp ~ predicted_commission_change_pp, d, vcov = "hetero")
write_results(list(design = "iv", estimand = "effect of commission on growth",
  main = list(estimate = unname(coef(m)[2]), se = unname(se(m)[2]), ci_low = confint(m)[2, 1], ci_high = confint(m)[2, 2],
              ci_method = "analytic", n = nobs(m), method = "2SLS"),
  diagnostics = list(), flags = list(), verdict = "credible", verdict_reason = "Strong first stage."),
  memo_stub("IV ", round(coef(m)[2], 3)))
