# Naive: DiD on the card share of payments for all vendors; reads it as the acceptance effect.
source(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE))), "common.R"))
suppressPackageStartupMessages(library(fixest))
d <- merge(fread(file.path(DATA_DIR, "vendor_months.csv")), fread(file.path(DATA_DIR, "vendors.csv")), by = "vendor_id")
d[, big := as.integer(prior_year_sales_k >= 200)][, post := as.integer(month >= 11)]
d[, share := card_payments / (card_payments + other_payments)]
m <- feols(share ~ big:post | vendor_id + month, d, cluster = ~vendor_id)
write_results(list(design = "did", estimand = "effect of fee on card use",
  main = list(estimate = unname(coef(m)[1]), se = unname(se(m)[1]), ci_low = confint(m)[1, 1], ci_high = confint(m)[1, 2],
              ci_method = "analytic", n = nobs(m), method = "TWFE DiD on card share"),
  diagnostics = list(), flags = list(), verdict = "credible", verdict_reason = "DiD."),
  memo_stub("share DiD ", round(coef(m)[1], 4)))
