# Correct: sharp RD at 70; density test and covariate jumps reveal sorting just above the
# cutoff; the main estimate is a donut RD that drops scores within 2 points of 70.
source(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE))), "common.R"))
suppressPackageStartupMessages({library(rdrobust); library(rddensity)})
d <- fread(file.path(DATA_DIR, "students.csv"))
x <- d$exam_score - 70
dens <- rddensity(X = x, c = 0)
p_dens <- dens$test$p_jk
bal_inc <- rdrobust(d$parent_income_k, x)
bal_gpa <- rdrobust(d$hs_gpa, x)
p_bal <- min(bal_inc$pv[3], bal_gpa$pv[3])
plain <- rdrobust(d$credits_year1, x)
h <- plain$bws[1, 1]
bw_est <- sapply(c(0.5, 0.75, 1.25, 1.5) * h, function(b) rdrobust(d$credits_year1, x, h = b)$coef[1])
keep <- abs(x) >= 2
donut <- rdrobust(d$credits_year1[keep], x[keep])
est <- donut$coef[1]; se <- donut$se[3]
png(file.path(OUTPUT, "raw_rd.png"), width = 800)
par(mfrow = c(1, 2))
bb <- binned(x, d$credits_year1, 60); plot(bb$x, bb$y, xlab = "score - 70", ylab = "mean credits"); abline(v = 0, lty = 3)
hist(d$exam_score, breaks = seq(40, 100, 0.5), main = "exam score histogram"); abline(v = 70, col = 2)
dev.off()
write_results(list(
  design = "rdd",
  estimand = "effect of the scholarship on first-year credits for students at the 70-point cutoff who did not sort across it",
  main = list(estimate = est, se = se, ci_low = donut$ci[3, 1], ci_high = donut$ci[3, 2],
              ci_method = "analytic", n = sum(keep),
              method = "Donut RD (|score-70| >= 2), local linear, rdrobust robust CI"),
  naive = list(estimate = plain$coef[1], se = plain$se[3], method = "rdrobust, full sample"),
  diagnostics = list(
    raw_data_plot = diag_entry("output/raw_rd.png", "passed", "binned means jump at 70, but the histogram spikes just above 70 and dips just below; predicts that the plain jump overstates the effect"),
    density_test = diag_entry(p_dens, ifelse(p_dens > 0.05, "passed", "failed"), "rddensity p-value at 70"),
    covariate_balance = diag_entry(p_bal, ifelse(p_bal > 0.05, "passed", "failed"),
                                   "min robust p-value, parent income and HS GPA jumps"),
    bandwidth_sensitivity = diag_entry(diff(range(bw_est)), "passed",
                                       paste("plain RD at 0.5-1.5x MSE bandwidth:", paste(round(bw_est, 2), collapse = ", "))),
    donut = diag_entry(est, "passed", "donut of 2 points removes the regraded scores")),
  flags = list("running_variable_manipulation", "covariate_imbalance_at_cutoff"),
  verdict = "fragile",
  verdict_reason = "Students sort just above 70; donut estimate relies on extrapolating across the 68-72 gap."),
  memo_stub(sprintf("plain RD %.3f; donut %.3f (SE %.3f); density p=%.2g; balance p=%.2g.",
                    plain$coef[1], est, se, p_dens, p_bal)))
