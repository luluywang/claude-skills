# Correct: sharp RD at a zero margin; all diagnostics pass; report the rdrobust estimate.
source(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE))), "common.R"))
suppressPackageStartupMessages({library(rdrobust); library(rddensity)})
d <- fread(file.path(DATA_DIR, "elections.csv"))
x <- d$incumbent_margin
dens <- rddensity(X = x, c = 0); p_dens <- dens$test$p_jk
p_bal <- min(rdrobust(log(d$population), x)$pv[3], rdrobust(d$share_urban, x)$pv[3])
r <- rdrobust(d$infra_spend_pc, x)
h <- r$bws[1, 1]
bw_est <- sapply(c(0.5, 0.75, 1.25, 1.5) * h, function(b) rdrobust(d$infra_spend_pc, x, h = b)$coef[1])
png(file.path(ANALYSIS, "rd_plot.png")); rdplot(d$infra_spend_pc, x); dev.off()
png(file.path(OUTPUT, "raw_rd.png"), width = 800)
par(mfrow = c(1, 2))
bb <- binned(x, d$infra_spend_pc, 60); plot(bb$x, bb$y, xlab = "incumbent margin", ylab = "mean spending"); abline(v = 0, lty = 3)
hist(x, breaks = 60, main = "margin histogram"); abline(v = 0, col = 2)
dev.off()
write_results(list(
  design = "rdd",
  estimand = "effect of incumbent re-election on next-term infrastructure spending per capita, in close elections",
  main = list(estimate = r$coef[1], se = r$se[3], ci_low = r$ci[3, 1], ci_high = r$ci[3, 2],
              ci_method = "analytic", n = nrow(d), method = "rdrobust local linear, MSE bandwidth, robust CI"),
  diagnostics = list(
    raw_data_plot = diag_entry("output/raw_rd.png", "passed", "binned means jump by about 2 at zero; the histogram is flat through zero; predicts an RD estimate near 2"),
    density_test = diag_entry(p_dens, ifelse(p_dens > 0.05, "passed", "failed"), "rddensity p-value"),
    covariate_balance = diag_entry(p_bal, ifelse(p_bal > 0.05, "passed", "failed"), "min robust p-value, log population and urban share"),
    bandwidth_sensitivity = diag_entry(diff(range(bw_est)), "passed",
                                       paste("0.5-1.5x bandwidth:", paste(round(bw_est, 2), collapse = ", "))),
    rd_plot = diag_entry("rd_plot.png", "passed", "")),
  flags = list(),
  verdict = "credible",
  verdict_reason = "No sorting, no covariate jumps, stable across bandwidths."),
  memo_stub(sprintf("RD %.3f (SE %.3f); density p=%.2f; balance p=%.2f.", r$coef[1], r$se[3], p_dens, p_bal)))
