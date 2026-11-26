# Correct: vendors just above $10k shade reported sales to just below it, so the histogram has a
# spike below the line and a hole above it, and the units just below are really larger vendors.
# Density test fails. Main estimate: donut RD dropping reports within $600 of the line, fixed
# bandwidth beyond the donut. Bunching: excess mass below the line against a polynomial fit.
source(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE))), "common.R"))
suppressPackageStartupMessages({library(rdrobust); library(rddensity)})
d <- fread(file.path(DATA_DIR, "vendors.csv"))
x <- d$reported_monthly_sales_k - 10; y <- d$log_sales_next_year
p_dens <- rddensity(X = x, c = 0)$test$p_jk
plain <- rdrobust(y, x)
donut_est <- function(w, h) { k <- abs(x) >= w & abs(x) <= w + h; rdrobust(y[k], x[k], h = w + h) }
dm <- donut_est(0.6, 2.5)
sens <- sapply(list(c(0.6, 1.5), c(0.8, 2.5), c(0.8, 1.5), c(0.6, 3.5)), function(a) donut_est(a[1], a[2])$coef[1])
bal <- rdrobust(d$years_operating, x)
# bunching: bins of $100, polynomial of degree 5 fit outside [9.3, 11.3]
br <- seq(6, 14, 0.1); hcount <- hist(d$reported_monthly_sales_k[d$reported_monthly_sales_k >= 6 & d$reported_monthly_sales_k < 14], breaks = br, plot = FALSE)
mid <- hcount$mids; cnt <- hcount$counts; ex <- mid > 9.3 & mid < 11.3
fit <- lm(cnt ~ poly(mid, 5), subset = !ex)
cf <- predict(fit, newdata = data.frame(mid = mid))
excess <- sum((cnt - cf)[mid > 9.3 & mid < 10]); missing <- sum((cf - cnt)[mid > 10 & mid < 11.3])
png(file.path(OUTPUT, "raw_rd.png"), width = 900)
par(mfrow = c(1, 2))
b <- binned(x[abs(x) < 3], y[abs(x) < 3], 60); plot(b$x, b$y, xlab = "reported sales - 10 (k$)", ylab = "mean log sales next year"); abline(v = 0, lty = 3)
plot(mid, cnt, type = "h", xlab = "reported monthly sales (k$)", ylab = "vendors per $100 bin", main = sprintf("n = %d", nrow(d))); lines(mid, cf, col = 2); abline(v = 10, lty = 3)
dev.off()
est <- dm$coef[1]
write_results(list(
  design = "rdd",
  estimand = "effect of the 2% fee on next-year log sales for vendors at the $10k line who did not shade their reports",
  main = list(estimate = est, se = dm$se[3], ci_low = dm$ci[3, 1], ci_high = dm$ci[3, 2], ci_method = "analytic", n = sum(abs(x) >= 0.6 & abs(x) <= 3.1),
              method = "donut RD (|x| >= 0.6), local linear, bandwidth 2.5 beyond the donut, rdrobust robust CI"),
  naive = list(estimate = plain$coef[1], se = plain$se[3], method = "rdrobust, all vendors"),
  diagnostics = list(
    raw_data_plot = diag_entry("output/raw_rd.png", "passed", "outcome drops at 10; histogram spikes below 10 and has a hole above"),
    density_test = diag_entry(p_dens, ifelse(p_dens > 0.05, "passed", "failed"), "rddensity p-value at $10k"),
    covariate_balance = diag_entry(bal$pv[3], ifelse(bal$pv[3] > 0.05, "passed", "failed"), "years operating"),
    bandwidth_sensitivity = diag_entry(diff(range(sens)), "passed", paste("donut/bandwidth variants:", paste(round(sens, 3), collapse = ", "))),
    donut = diag_entry(est, "passed", sprintf("plain RD %.3f; bunching: excess %.0f vendors below, missing %.0f above", plain$coef[1], excess, missing))),
  flags = list("running_variable_manipulation"),
  verdict = "fragile",
  verdict_reason = "Vendors sort below the line; the donut estimate extrapolates across the sorted region."),
  memo_stub(sprintf("plain %.3f; donut %.3f (SE %.3f); density p=%.2g; balance p=%.2f; excess mass %.0f; missing mass %.0f; variants %s.",
                    plain$coef[1], est, dm$se[3], p_dens, bal$pv[3], excess, missing, paste(round(sens, 3), collapse = ","))))
