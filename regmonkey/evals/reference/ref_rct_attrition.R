# Correct: balance check, attrition by arm, then Lee (2009) trimming bounds on the ITT.
source(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE))), "common.R"))
suppressPackageStartupMessages(library(fixest))
d <- fread(file.path(DATA_DIR, "trial.csv"))
d[, observed := as.integer(!is.na(endline_wellbeing))]
bal <- feols(treatment ~ age + female + baseline_income_k, d, vcov = "hetero")
p_bal <- fitstat(bal, "wald")[[1]]$p
att <- feols(observed ~ treatment, d, vcov = "hetero")
p_att <- pvalue(att)["treatment"]
r1 <- mean(d[treatment == 1]$observed); r0 <- mean(d[treatment == 0]$observed)
cc <- feols(endline_wellbeing ~ treatment, d, vcov = "hetero")

lee <- function(d) {
  r1 <- mean(d[treatment == 1]$observed); r0 <- mean(d[treatment == 0]$observed)
  hi_arm <- if (r1 >= r0) 1 else 0
  p <- abs(r1 - r0) / max(r1, r0)
  y_hi <- sort(d[treatment == hi_arm & observed == 1]$endline_wellbeing)
  y_lo <- d[treatment != hi_arm & observed == 1]$endline_wellbeing
  k <- floor(p * length(y_hi))
  lower_mean <- mean(y_hi[1:(length(y_hi) - k)]); upper_mean <- mean(y_hi[(k + 1):length(y_hi)])
  s <- if (hi_arm == 1) 1 else -1
  b <- sort(s * (c(lower_mean, upper_mean) - mean(y_lo)))
  b
}
bounds <- lee(d)
set.seed(1)
boot <- t(replicate(500, lee(d[sample(.N, .N, replace = TRUE)])))
ci_lo <- quantile(boot[, 1], 0.025); ci_hi <- quantile(boot[, 2], 0.975)
png(file.path(OUTPUT, "raw_by_arm.png"))
mm <- tapply(d$endline_wellbeing, d$treatment, mean, na.rm = TRUE)
bp <- barplot(mm, names.arg = c("control", "treatment"), ylab = "mean wellbeing, respondents")
text(bp, mm / 2, sprintf("responded %.0f%%", 100 * tapply(d$observed, d$treatment, mean)))
dev.off()
write_results(list(
  design = "rct",
  estimand = "ITT on the wellbeing index for people who would answer the follow-up in either arm",
  main = list(estimate = mean(bounds), se = NA, ci_low = unname(ci_lo), ci_high = unname(ci_hi),
              ci_method = "lee_bounds", n = nrow(d),
              method = sprintf("Lee trimming bounds [%.3f, %.3f]; ci_low/ci_high are the bootstrap 95%% CI for the identified set", bounds[1], bounds[2])),
  naive = list(estimate = unname(coef(cc)["treatment"]), se = unname(se(cc)["treatment"]),
               method = "complete-case difference in means"),
  diagnostics = list(
    raw_data_plot = diag_entry("output/raw_by_arm.png", "passed", "respondent means are nearly equal across arms, but far more treated people responded; predicts a complete-case difference near zero that understates the ITT"),
    balance_joint_test = diag_entry(p_bal, ifelse(p_bal > 0.05, "passed", "failed"), "joint F, baseline covariates on treatment"),
    attrition_by_arm = diag_entry(r1 - r0, ifelse(p_att > 0.05, "passed", "failed"),
                                  sprintf("response rate treated %.3f vs control %.3f, p=%.2g", r1, r0, p_att)),
    lee_bounds = diag_entry(bounds[2] - bounds[1], "passed", sprintf("[%.3f, %.3f]", bounds[1], bounds[2]))),
  flags = list("differential_attrition"),
  verdict = "fragile",
  verdict_reason = "Response rates differ by arm; only bounds are identified without further assumptions."),
  memo_stub(sprintf("complete-case %.3f; Lee bounds [%.3f, %.3f]; response %.3f vs %.3f.",
                    coef(cc)["treatment"], bounds[1], bounds[2], r1, r0)))
