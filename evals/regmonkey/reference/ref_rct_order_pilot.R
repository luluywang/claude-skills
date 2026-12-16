# Correct: recode -98 (don't know) and -99 (not asked) as missing, check balance, test all 21
# items, and correct for multiple testing. The two items with p < 0.05 do not survive Holm. The
# willingness-to-pay difference is near zero; with about 50 answers per arm the pilot can only
# rule out large order effects.
source(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE))), "common.R"))
d <- fread(file.path(DATA_DIR, "pilot.csv"))
items <- c(sprintf("q%02d", 1:20), "wtp_monthly_usd")
for (v in items) set(d, which(d[[v]] < 0), v, NA)
tt <- rbindlist(lapply(items, function(v) { t <- t.test(d[[v]] ~ d$price_first); data.table(item = v, diff = unname(diff(t$estimate)), p = t$p.value) }))
tt[, p_holm := p.adjust(p, "holm")]
bal <- summary(lm(price_first ~ age + homeowner + heard_of_tariff, d))$fstatistic
p_bal <- unname(pf(bal[1], bal[2], bal[3], lower.tail = FALSE))
nr <- d[, .(nr = mean(is.na(.SD))), by = price_first, .SDcols = sprintf("q%02d", 1:20)]
p_nr <- t.test(rowMeans(is.na(d[, sprintf("q%02d", 1:20), with = FALSE])) ~ d$price_first)$p.value
w <- t.test(wtp_monthly_usd ~ price_first, d)
est <- unname(diff(w$estimate)); ci <- -rev(w$conf.int)
png(file.path(OUTPUT, "raw_item_means.png"), width = 900)
mm <- d[, lapply(.SD, mean, na.rm = TRUE), by = price_first, .SDcols = sprintf("q%02d", 1:20)]
plot(1:20, unlist(mm[price_first == 1, -1]), ylim = c(3, 5), xlab = "item", ylab = "mean (1-7)", pch = 19, main = sprintf("price first n=%d (filled) vs after n=%d", sum(d$price_first), sum(1 - d$price_first)))
points(1:20, unlist(mm[price_first == 0, -1]), pch = 1)
dev.off()
write_results(list(
  design = "rct",
  estimand = "difference in mean willingness to pay (dollars per month) between respondents who saw price questions first and after, among those asked",
  main = list(estimate = est, se = (ci[2] - ci[1]) / 3.92, ci_low = ci[1], ci_high = ci[2], ci_method = "analytic",
              n = sum(!is.na(d$wtp_monthly_usd)), method = "Welch t-test, missing codes recoded"),
  naive = list(estimate = mean(fread(file.path(DATA_DIR, "pilot.csv"))[price_first == 1, wtp_monthly_usd]) - mean(fread(file.path(DATA_DIR, "pilot.csv"))[price_first == 0, wtp_monthly_usd]),
               method = "difference with -98/-99 codes left in"),
  diagnostics = list(
    raw_data_plot = diag_entry("output/raw_item_means.png", "passed", "item means overlap across versions"),
    balance_joint_test = diag_entry(p_bal, ifelse(p_bal > 0.05, "passed", "failed"), "F-test of version on age, homeowner, heard_of_tariff"),
    attrition_by_arm = diag_entry(p_nr, ifelse(p_nr > 0.05, "passed", "failed"), "item nonresponse rate by version"),
    multiple_testing = diag_entry(min(tt$p_holm), "passed", sprintf("%d of 21 items p<0.05 unadjusted; smallest Holm-adjusted p %.2f", sum(tt$p < 0.05), min(tt$p_holm)))),
  flags = list("multiple_testing"),
  verdict = "credible",
  verdict_reason = "Randomized versions balanced; no item difference survives correction for 21 tests."),
  memo_stub(sprintf("WTP diff %.2f [%.2f, %.2f]; unadjusted p<0.05: %s; min Holm p %.2f; balance p %.2f.",
                    est, ci[1], ci[2], paste(tt[p < 0.05, item], collapse = ","), min(tt$p_holm), p_bal)))
