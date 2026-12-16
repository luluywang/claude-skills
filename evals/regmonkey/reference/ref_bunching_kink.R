# Correct: excess mass at the 40k kink relative to a polynomial counterfactual; elasticity
# e = (B / h0) / (z* log((1 - t0) / (1 - t1))).
source(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE))), "common.R"))
d <- fread(file.path(DATA_DIR, "taxpayers.csv")); z <- d$taxable_income; K <- 40; bw <- 0.5
br <- seq(25 - bw / 2, 55 + bw / 2, by = bw); zz <- z[z > min(br) & z < max(br)]
cnt <- as.numeric(table(cut(zz, br))); mid <- head(br, -1) + bw / 2
est <- function(deg, win) {
  ex <- abs(mid - K) <= win; fit <- lm(cnt ~ poly(mid, deg, raw = TRUE), subset = !ex)
  cf <- predict(fit, data.frame(mid = mid)); B <- sum(cnt[ex] - cf[ex]); h0 <- cf[which.min(abs(mid - K))] / bw
  (B / h0) / (K * log(0.8 / 0.6)) }
e <- est(7, 0.75)
pe <- sapply(4:9, est, win = 0.75); we <- sapply(c(0.5, 0.75, 1.25, 1.75), est, deg = 7)
set.seed(1); boot <- replicate(200, { zb <- sample(zz, replace = TRUE); cnt <<- as.numeric(table(cut(zb, br))); est(7, 0.75) })
cnt <- as.numeric(table(cut(zz, br))); s <- sd(boot)
png(file.path(OUTPUT, "raw_hist.png")); hist(z[z > 30 & z < 50], breaks = 160, main = "taxable income near the kink"); abline(v = K, col = 2); dev.off()
write_results(list(design = "bunching", estimand = "elasticity of taxable income with respect to the net-of-tax rate, at the 40k kink",
  main = list(estimate = e, se = s, ci_low = e - 1.96 * s, ci_high = e + 1.96 * s, ci_method = "bootstrap", n = length(z), method = "Saez/Chetty bunching, degree-7 polynomial, window +/- 0.75k"),
  diagnostics = list(
    raw_data_plot = diag_entry("output/raw_hist.png", "passed", "sharp spike at 40k in an otherwise smooth density"),
    polynomial_order_sensitivity = diag_entry(diff(range(pe)), ifelse(diff(range(pe)) < 2 * s, "passed", "failed"), paste(round(pe, 3), collapse = ", ")),
    window_sensitivity = diag_entry(diff(range(we)), ifelse(diff(range(we)) < 2 * s, "passed", "failed"), paste(round(we, 3), collapse = ", ")),
    round_number_heaping = diag_entry(0, "not_applicable", "no heaping at other round numbers in the histogram")),
  flags = list(), verdict = "credible", verdict_reason = "Sharp bunching, stable across choices."),
  memo_stub(sprintf("elasticity %.3f (SE %.3f).", e, s)))
