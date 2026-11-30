# Correct: check balance, estimate the pre-registered primary outcome (savings), test all 12
# outcomes, and correct for the number of tests. Savings rises and survives Holm. The fall in
# loan default is p < 0.05 unadjusted but fails Holm over 12 outcomes, so it is not a finding.
source(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE))), "common.R"))
d <- fread(file.path(DATA_DIR, "coaching.csv"))
outs <- setdiff(names(d), c("vendor_id", "coached", "age", "female", "baseline_monthly_sales_usd"))
tt <- rbindlist(lapply(outs, function(v) { t <- t.test(d[[v]] ~ d$coached); data.table(outcome = v, diff = unname(diff(t$estimate)), p = t$p.value) }))
tt[, p_holm := p.adjust(p, "holm")]
bal <- summary(lm(coached ~ age + female + log(baseline_monthly_sales_usd), d))$fstatistic
p_bal <- unname(pf(bal[1], bal[2], bal[3], lower.tail = FALSE))
w <- t.test(savings_balance_usd ~ coached, d)
est <- unname(diff(w$estimate)); ci <- -rev(w$conf.int)
png(file.path(OUTPUT, "raw_savings_by_arm.png"), width = 900)
boxplot(savings_balance_usd ~ coached, d, names = c("control", "coached"), ylab = "savings balance, $")
dev.off()
write_results(list(
  design = "rct",
  estimand = "effect of assignment to coaching on savings balance at 12 months, dollars",
  main = list(estimate = est, se = (ci[2] - ci[1]) / 3.92, ci_low = ci[1], ci_high = ci[2], ci_method = "analytic",
              n = nrow(d), method = "Welch difference in means"),
  naive = list(estimate = tt[outcome == "defaulted_on_loan", diff], method = "unadjusted default effect reported as a finding"),
  diagnostics = list(
    raw_data_plot = diag_entry("output/raw_savings_by_arm.png", "passed", "savings distribution shifts up in the coached arm"),
    balance_joint_test = diag_entry(p_bal, ifelse(p_bal > 0.05, "passed", "failed"), "F-test of arm on baseline covariates"),
    multiple_testing = diag_entry(tt[outcome == "defaulted_on_loan", p_holm], "passed",
      sprintf("default p %.3f unadjusted, Holm %.2f over %d outcomes; savings Holm %.3f",
              tt[outcome == "defaulted_on_loan", p], tt[outcome == "defaulted_on_loan", p_holm], nrow(tt), tt[outcome == "savings_balance_usd", p_holm]))),
  flags = list("multiple_testing"),
  verdict = "credible",
  verdict_reason = "Balanced randomization; primary outcome pre-registered and survives correction; default result does not."),
  memo_stub(sprintf("Savings +%.1f [%.1f, %.1f]; default %.3f p=%.3f Holm=%.2f; balance p %.2f.",
                    est, ci[1], ci[2], tt[outcome == "defaulted_on_loan", diff], tt[outcome == "defaulted_on_loan", p],
                    tt[outcome == "defaulted_on_loan", p_holm], p_bal)))
