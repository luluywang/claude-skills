# Correct: the predicted commission change also "predicts" sales growth in years 1-2, before the
# cap existed, so the instrument picks up a growth trend (small-order restaurants grow faster).
# The placebo fails. Assuming each restaurant's trend is stable, difference out the pre-cap
# growth: 2SLS of (growth y2-y3 minus growth y1-y2) on the commission change.
source(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE))), "common.R"))
suppressPackageStartupMessages(library(fixest))
d <- fread(file.path(DATA_DIR, "restaurants.csv"))
d[, dg := sales_growth_y2_y3 - sales_growth_y1_y2]
iv_post <- feols(sales_growth_y2_y3 ~ 1 | commission_change_pp ~ predicted_commission_change_pp, d, vcov = "hetero")
iv_pre <- feols(sales_growth_y1_y2 ~ 1 | commission_change_pp ~ predicted_commission_change_pp, d, vcov = "hetero")
rf_pre <- feols(sales_growth_y1_y2 ~ predicted_commission_change_pp, d, vcov = "hetero")
rf_post <- feols(sales_growth_y2_y3 ~ predicted_commission_change_pp, d, vcov = "hetero")
iv_dg <- feols(dg ~ 1 | commission_change_pp ~ predicted_commission_change_pp, d, vcov = "hetero")
iv_ctl <- feols(sales_growth_y2_y3 ~ log(avg_order_usd) | commission_change_pp ~ predicted_commission_change_pp, d, vcov = "hetero")
ols <- feols(sales_growth_y2_y3 ~ commission_change_pp, d, vcov = "hetero")
fs_f <- unname(fitstat(iv_post, "ivwald")[[1]]$stat)
p_pre <- unname(pvalue(rf_pre)["predicted_commission_change_pp"])
png(file.path(OUTPUT, "raw_growth_by_predicted.png"), width = 800)
b1 <- binned(d$predicted_commission_change_pp, d$sales_growth_y1_y2, 20)
b2 <- binned(d$predicted_commission_change_pp, d$sales_growth_y2_y3, 20)
plot(b1$x, b1$y, ylim = range(c(b1$y, b2$y)), xlab = "predicted commission change (pp)", ylab = "mean sales growth (%)", pch = 1)
points(b2$x, b2$y, pch = 19); legend("topright", c("years 1-2 (before cap)", "years 2-3 (after)"), pch = c(1, 19))
dev.off()
est <- unname(coef(iv_dg)["fit_commission_change_pp"]); se <- unname(se(iv_dg)["fit_commission_change_pp"])
write_results(list(
  design = "iv",
  estimand = "effect of a 1 pp change in the commission rate on sales growth (percent), restaurants whose commission the cap moved",
  main = list(estimate = est, se = se, ci_low = est - 1.96 * se, ci_high = est + 1.96 * se, ci_method = "analytic",
              n = nobs(iv_dg), method = "2SLS on the change in growth (y2-y3 minus y1-y2), predicted commission change as instrument"),
  naive = list(estimate = unname(coef(iv_post)["fit_commission_change_pp"]), se = unname(se(iv_post)["fit_commission_change_pp"]),
               method = "2SLS on growth y2-y3"),
  diagnostics = list(
    raw_data_plot = diag_entry("output/raw_growth_by_predicted.png", "passed", "growth falls with the predicted change in both years, before and after the cap; the gap between years is what the cap adds"),
    first_stage_f_effective = diag_entry(fs_f, ifelse(fs_f > 23, "passed", "failed"), "first-stage Wald F, heteroskedasticity-robust"),
    reduced_form = diag_entry(unname(coef(rf_post)[2]), "passed", sprintf("post-period reduced form; pre-period reduced form %.3f", coef(rf_pre)[2])),
    ols_vs_iv = diag_entry(unname(coef(ols)[2]), "passed", "OLS on growth y2-y3"),
    exclusion_checks = diag_entry(p_pre, ifelse(p_pre > 0.05, "passed", "failed"),
                                  sprintf("placebo: predicted change on years 1-2 growth, IV-scaled %.3f", coef(iv_pre)["fit_commission_change_pp"]))),
  flags = list("placebo_failure"),
  verdict = "fragile",
  verdict_reason = "The instrument predicts growth before the cap; the estimate assumes each restaurant's growth trend is stable across the two years."),
  memo_stub(sprintf("IV post %.3f; IV placebo %.3f; differenced IV %.3f (SE %.3f); with log order control %.3f; F %.0f.",
                    coef(iv_post)["fit_commission_change_pp"], coef(iv_pre)["fit_commission_change_pp"], est, se, coef(iv_ctl)["fit_commission_change_pp"], fs_f)))
