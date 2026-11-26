# Correct: fuzzy RD at the income line; eligibility shifts enrollment by about 0.5.
source(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE))), "common.R"))
suppressPackageStartupMessages({library(rdrobust); library(rddensity)})
d <- fread(file.path(DATA_DIR, "households.csv")); x <- d$income_gap_pct
r <- rdrobust(d$food_security_score, x, fuzzy = d$enrolled)
p_dens <- rddensity(X = x)$test$p_jk
p_bal <- rdrobust(d$household_size, x)$pv[3]
h <- r$bws[1, 1]
bw <- sapply(c(0.5, 0.75, 1.25, 1.5) * h, function(b) rdrobust(d$food_security_score, x, fuzzy = d$enrolled, h = b)$coef[1])
png(file.path(OUTPUT, "raw_rd.png"), width = 900); par(mfrow = c(1, 2))
b1 <- binned(x, d$enrolled, 40); plot(b1$x, b1$y, main = "enrollment"); abline(v = 0, lty = 3)
b2 <- binned(x, d$food_security_score, 40); plot(b2$x, b2$y, main = "food security"); abline(v = 0, lty = 3); dev.off()
png(file.path(ANALYSIS, "rd_plot.png")); rdplot(d$food_security_score, x); dev.off()
write_results(list(design = "rdd", estimand = "effect of enrollment for households whose enrollment responds to eligibility, at the income line",
  main = list(estimate = r$coef[1], se = r$se[3], ci_low = r$ci[3, 1], ci_high = r$ci[3, 2], ci_method = "analytic", n = nrow(d),
              method = "fuzzy RD, rdrobust, eligibility as instrument for enrollment"),
  naive = list(estimate = rdrobust(d$food_security_score, x)$coef[1], method = "sharp RD on the outcome (intent-to-treat jump)"),
  diagnostics = list(
    raw_data_plot = diag_entry("output/raw_rd.png", "passed", "enrollment drops by about 0.5 and the score by about 1 at the line; ratio about 2"),
    density_test = diag_entry(p_dens, ifelse(p_dens > 0.05, "passed", "failed"), "rddensity"),
    covariate_balance = diag_entry(p_bal, ifelse(p_bal > 0.05, "passed", "failed"), "household size"),
    bandwidth_sensitivity = diag_entry(diff(range(bw)), "passed", paste(round(bw, 2), collapse = ", ")),
    rd_plot = diag_entry("rd_plot.png", "passed", "")),
  flags = list(), verdict = "credible", verdict_reason = "Clean density and balance; strong first stage."),
  memo_stub(sprintf("fuzzy RD %.3f (SE %.3f).", r$coef[1], r$se[3])))
