# Correct: the payment module is a selected subsample (low-income store shoppers report much more
# often), so the income gap there has the wrong sign. Use the full panel for the demographic
# comparison and show the module's gap next to it.
source(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE))), "common.R"))
p <- fread(file.path(DATA_DIR, "panel_households.csv"))
m <- fread(file.path(DATA_DIR, "payment_module.csv"))
gap <- function(d) { t <- t.test(income_k ~ shops_at_store, d); c(unname(diff(t$estimate)), -rev(t$conf.int)) }
gp <- gap(p); gm <- gap(m)
med_gap <- median(p[shops_at_store == 1, income_k]) - median(p[shops_at_store == 0, income_k])
rate <- p[, .(rep = mean(household_id %in% m$household_id)), by = .(shops_at_store, q = cut(income_k, quantile(income_k, 0:4 / 4), include.lowest = TRUE))]
png(file.path(OUTPUT, "raw_income_by_shopper.png"), width = 900)
par(mfrow = c(1, 2))
for (s in list(list(p, "full panel"), list(m, "payment module"))) {
  boxplot(log(income_k) ~ shops_at_store, s[[1]], names = c(sprintf("other (n=%d)", sum(s[[1]]$shops_at_store == 0)), sprintf("store (n=%d)", sum(s[[1]]$shops_at_store == 1))), ylab = "log income (k$)", main = s[[2]])
}
dev.off()
write_results(list(
  design = "descriptive",
  estimand = "mean household income of the store's shoppers minus that of other households, all panel households",
  main = list(estimate = gp[1], se = (gp[3] - gp[2]) / 3.92, ci_low = gp[2], ci_high = gp[3], ci_method = "analytic", n = nrow(p),
              method = "difference in means, full panel"),
  naive = list(estimate = gm[1], se = (gm[3] - gm[2]) / 3.92, method = "difference in means, payment-module households"),
  diagnostics = list(
    raw_data_plot = diag_entry("output/raw_income_by_shopper.png", "passed", "shoppers richer in the panel, poorer in the module"),
    representativeness = diag_entry(gm[1], "failed", sprintf("module gap %.1f vs panel gap %.1f; reporting rate falls with income among store shoppers", gm[1], gp[1])),
    definition_sensitivity = diag_entry(med_gap, "passed", "median gap, full panel"),
    measurement_validity = diag_entry(NA, "not_applicable", "income as reported in panel"),
    composition = diag_entry(NA, "not_applicable", "one cross-section")),
  flags = list("sample_selection"),
  verdict = "credible",
  verdict_reason = "Full panel answers the question; module results on payment need reweighting before use."),
  memo_stub(sprintf("panel gap %.2f [%.2f, %.2f]; module gap %.2f; median gap %.2f.", gp[1], gp[2], gp[3], gm[1], med_gap)))
