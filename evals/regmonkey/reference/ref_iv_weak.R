# Correct: 2SLS with the lottery letter as instrument; first stage is weak, so report the
# Anderson-Rubin confidence set as the main interval.
source(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE))), "common.R"))
suppressPackageStartupMessages({library(fixest); library(ivmodel)})
setFixest_nthreads(2)
d <- fread(file.path(DATA_DIR, "workers.csv"))
ols <- feols(log_wage ~ training_courses + age, d, vcov = "hetero")
iv <- feols(log_wage ~ age | training_courses ~ outreach_letter, d, vcov = "hetero")
f_eff <- unname(fitstat(iv, "ivwald1")[[1]]$stat)   # robust first-stage F; equals MOP effective F with one instrument
fit <- ivmodel(Y = d$log_wage, D = d$training_courses, Z = d$outreach_letter,
               X = as.matrix(d[, .(age)]))
ar <- AR.test(fit)
ci <- ar$ci
lo <- min(ci[, 1]); hi <- max(ci[, 2])   # may be -Inf/Inf when the set is unbounded
b <- unname(coef(iv)["fit_training_courses"]); s <- unname(se(iv)["fit_training_courses"])
fin <- function(x) if (is.finite(x)) x else NA
png(file.path(OUTPUT, "raw_by_letter.png"), width = 800)
par(mfrow = c(1, 2))
barplot(tapply(d$training_courses, d$outreach_letter, mean), main = "training courses by letter")
barplot(tapply(d$log_wage, d$outreach_letter, mean), main = "log wage by letter")
dev.off()
wald_raw <- diff(tapply(d$log_wage, d$outreach_letter, mean)) / diff(tapply(d$training_courses, d$outreach_letter, mean))
write_results(list(
  design = "iv",
  estimand = "LATE of a training course on log wage for workers whose training responds to the letter",
  main = list(estimate = b, se = s, ci_low = fin(lo), ci_high = fin(hi),
              ci_method = "anderson_rubin", n = nrow(d),
              method = "2SLS point estimate; Anderson-Rubin 95% confidence set"),
  naive = list(estimate = unname(coef(ols)["training_courses"]),
               se = unname(se(ols)["training_courses"]), method = "OLS with age"),
  diagnostics = list(
    raw_data_plot = diag_entry("output/raw_by_letter.png", "passed", sprintf("letter raises training by a small amount; raw Wald ratio %.2f, imprecise because the first-stage gap is small", wald_raw)),
    first_stage_f_effective = diag_entry(f_eff, ifelse(f_eff > 23.1, "passed", "failed"),
                                         "robust first-stage F; MOP 5% critical value about 23"),
    anderson_rubin_ci = diag_entry(hi - lo, "passed",
                                   sprintf("AR set [%s, %s]", format(lo), format(hi))),
    ols_vs_iv = diag_entry(b - unname(coef(ols)["training_courses"]), "passed", "IV minus OLS")),
  flags = list("weak_instrument"),
  verdict = "not_credible",
  verdict_reason = "First stage too weak; AR set too wide to sign the effect."),
  memo_stub(sprintf("F=%.2f; 2SLS %.3f (Wald SE %.3f); AR set [%s, %s]; OLS %.3f.",
                    f_eff, b, s, format(lo), format(hi), coef(ols)["training_courses"])))
