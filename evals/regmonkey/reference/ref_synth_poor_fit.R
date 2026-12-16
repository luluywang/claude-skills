# Correct: plain synthetic control cannot reach the treated state's level (outside the donors'
# range), so pre-fit is poor. Use a demeaned (intercept-shifted) synthetic control instead.
source(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE))), "common.R"))
d <- fread(file.path(DATA_DIR, "states.csv"))
W <- dcast(d, year ~ state, value.var = "employment_rate"); yrs <- W$year; M <- as.matrix(W[, -1])
tr <- "Treated State"; pre <- yrs < 2014
sc <- function(y1, Y0, demean) {
  if (demean) { y1 <- y1 - mean(y1[pre]); Y0 <- sweep(Y0, 2, colMeans(Y0[pre, , drop = FALSE])) }
  obj <- function(th) { w <- exp(th) / sum(exp(th)); sum((y1[pre] - Y0[pre, ] %*% w)^2) }
  th <- optim(rep(0, ncol(Y0)), obj, method = "BFGS", control = list(maxit = 2000))$par
  w <- exp(th) / sum(exp(th)); gap <- y1 - Y0 %*% w
  list(w = w, gap = gap, pre_rmspe = sqrt(mean(gap[pre]^2)), post = mean(gap[!pre]),
       ratio = sqrt(mean(gap[!pre]^2)) / sqrt(mean(gap[pre]^2)))
}
y1 <- M[, tr]; Y0 <- M[, colnames(M) != tr]
plain <- sc(y1, Y0, FALSE); dm <- sc(y1, Y0, TRUE)
ratios <- sapply(colnames(Y0), function(s) sc(Y0[, s], cbind(Y0[, colnames(Y0) != s], y1), TRUE)$ratio)
p_perm <- mean(c(ratios, dm$ratio) >= dm$ratio)
png(file.path(OUTPUT, "raw_paths.png")); matplot(yrs, Y0, type = "l", col = "gray", lty = 1, ylim = range(M)); lines(yrs, y1, lwd = 2); abline(v = 2013.5, lty = 3); dev.off()
write_results(list(design = "synth", estimand = "effect of the 2014 minimum wage increase on the treated state's teen employment rate, 2014-2019",
  main = list(estimate = dm$post, se = NA, ci_low = NA, ci_high = NA, ci_method = "permutation", n = nrow(d),
              method = "demeaned synthetic control (weights on pre-period deviations from unit means)"),
  naive = list(estimate = plain$post, method = "plain synthetic control on levels"),
  diagnostics = list(
    raw_data_plot = diag_entry("output/raw_paths.png", "passed", "treated state lies above every donor in every year; it moves with the donors before 2014 and rises about 1 point after"),
    pre_fit_rmspe = diag_entry(plain$pre_rmspe, "failed", sprintf("plain SC pre-RMSPE %.2f (treated level outside donor range); demeaned SC pre-RMSPE %.2f", plain$pre_rmspe, dm$pre_rmspe)),
    placebo_inference = diag_entry(p_perm, ifelse(p_perm <= 0.1, "passed", "failed"), "rank of post/pre RMSPE ratio, demeaned SC")),
  flags = list("poor_pre_fit"), verdict = "fragile", verdict_reason = "Levels cannot be matched; the estimate relies on a demeaned comparison."),
  memo_stub(sprintf("plain SC %.2f (pre-RMSPE %.2f); demeaned SC %.2f; placebo p=%.2f.", plain$post, plain$pre_rmspe, dm$post, p_perm)))
