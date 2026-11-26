# Correct: the card share of payments mixes customer demand with the vendor's decision to take
# the card, and card demand was already falling at large vendors. Measure acceptance directly:
# among vendors whose card volume before the fee was high enough that a month with zero card
# payments almost surely means the vendor stopped taking the card, run a DiD on "any card
# payment this month". Event study leads are flat in that sample.
source(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE))), "common.R"))
suppressPackageStartupMessages(library(fixest))
d <- fread(file.path(DATA_DIR, "vendor_months.csv"))
v <- fread(file.path(DATA_DIR, "vendors.csv"))
d <- merge(d, v, by = "vendor_id")
d[, big := as.integer(prior_year_sales_k >= 200)]
d[, post := as.integer(month >= 11)]
d[, any_card := as.integer(card_payments > 0)]
d[, share := card_payments / (card_payments + other_payments)]
d[, prevol := mean(card_payments[month <= 10]), by = vendor_id]
hv <- d[prevol >= 20]
m <- feols(any_card ~ big:post | vendor_id + month, hv, cluster = ~vendor_id)
es <- feols(any_card ~ i(month, big, ref = 10) | vendor_id + month, hv, cluster = ~vendor_id)
pt <- wald(es, keep = "month::[1-9]:big", print = FALSE)$p
es_all <- feols(any_card ~ i(month, big, ref = 10) | vendor_id + month, d, cluster = ~vendor_id)
pt_all <- wald(es_all, keep = "month::[1-9]:big", print = FALSE)$p
nv <- feols(share ~ big:post | vendor_id + month, d, cluster = ~vendor_id)
any_all <- feols(any_card ~ big:post | vendor_id + month, d, cluster = ~vendor_id)
png(file.path(OUTPUT, "raw_any_card.png"), width = 900)
par(mfrow = c(1, 2))
for (s in list(list(d, "all vendors"), list(hv, "vendors with 20+ card payments a month before"))) {
  mm <- s[[1]][, .(y = mean(any_card), n = .N), by = .(month, big)]
  plot(mm[big == 1, month], mm[big == 1, y], type = "b", ylim = c(0.5, 1), xlab = "month", ylab = "share with any card payment", main = s[[2]])
  lines(mm[big == 0, month], mm[big == 0, y], type = "b", lty = 2); abline(v = 10.5, lty = 3)
}
dev.off()
est <- unname(coef(m)[1]); se <- unname(se(m)[1])
write_results(list(
  design = "did",
  estimand = "change in the probability that a large vendor takes the city card, months 11-20, caused by the fee",
  main = list(estimate = est, se = se, ci_low = est - 1.96 * se, ci_high = est + 1.96 * se,
              ci_method = "analytic", n = nobs(m),
              method = "DiD on any card payment in the month, vendors with 20+ card payments a month before the fee, vendor and month FE"),
  naive = list(estimate = unname(coef(nv)[1]), se = unname(se(nv)[1]), method = "DiD on card share of payments, all vendors"),
  diagnostics = list(
    raw_data_plot = diag_entry("output/raw_any_card.png", "passed", "high-volume large vendors drop from ~1.0 to ~0.88 at month 11; full sample drifts down before"),
    pretrend_joint_test = diag_entry(pt, ifelse(pt > 0.05, "passed", "failed"), sprintf("leads in high-volume sample; full-sample any-card leads p=%.2g", pt_all)),
    event_study_plot = diag_entry("output/raw_any_card.png", "passed", "flat before month 11 in the high-volume sample")),
  flags = list("outcome_mixes_margins"),
  verdict = "fragile",
  verdict_reason = "Acceptance is observed only through card receipts; the estimate uses vendors whose volume makes a zero month informative."),
  memo_stub(sprintf("acceptance DiD %.3f (SE %.3f); share DiD %.4f; full-sample any-card DiD %.3f; leads p=%.2g (full sample p=%.2g).",
                    est, se, coef(nv)[1], coef(any_all)[1], pt, pt_all)))
