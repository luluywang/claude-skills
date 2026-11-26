# Correct: event study shows a pre-trend; report HonestDiD smoothness-restriction CI
# (Delta^SD; M = 0 is linear extrapolation of the pre-trend) for the average post effect.
source(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE))), "common.R"))
suppressPackageStartupMessages({library(fixest); library(HonestDiD)})
setFixest_nthreads(2)
d <- fread(file.path(DATA_DIR, "district_panel.csv"))
d[, post := as.integer(year >= 2016)]
es <- feols(test_score ~ i(year, reform_district, ref = 2015) | district_id + year, d,
            cluster = ~district_id)
b <- coef(es); V <- vcov(es)
pre <- grep("201[1-4]", names(b)); post <- grep("20(1[6-9]|20)", names(b))
wt <- wald(es, keep = "201[1-4]", print = FALSE)
naive <- feols(test_score ~ post:reform_district | district_id + year, d, cluster = ~district_id)

l_vec <- rep(1 / length(post), length(post))
hd <- createSensitivityResults(betahat = b[c(pre, post)], sigma = V[c(pre, post), c(pre, post)],
                               numPrePeriods = length(pre), numPostPeriods = length(post),
                               Mvec = c(0, 0.01, 0.02), l_vec = l_vec)
m0 <- hd[hd$M == 0, ]
lo <- m0$lb; hi <- m0$ub
nv <- unname(coef(naive)[1])
png(file.path(OUTPUT, "raw_group_means.png"))
gm <- d[, .(y = mean(test_score)), by = .(reform_district, year)]
plot(gm[reform_district == 1]$year, gm[reform_district == 1]$y - gm[reform_district == 0]$y, type = "b",
     xlab = "year", ylab = "reform minus other districts, mean score"); abline(v = 2015.5, lty = 3)
dev.off()
write_results(list(
  design = "did",
  estimand = "average effect on test scores in reform districts, 2016-2020",
  main = list(estimate = (lo + hi) / 2, se = NA, ci_low = lo, ci_high = hi,
              ci_method = "honest_did", n = nrow(d),
              method = "Event study; HonestDiD Delta^SD, M = 0 (linear pre-trend extrapolated)"),
  naive = list(estimate = nv, se = unname(se(naive)[1]), method = "2x2 DiD, district and year FE"),
  diagnostics = list(
    raw_data_plot = diag_entry("output/raw_group_means.png", "passed", "gap between reform and other districts widens at the same rate before and after 2016; predicts a positive naive DiD but no break at 2016"),
    pretrend_joint_test = diag_entry(wt$p, ifelse(wt$p > 0.05, "passed", "failed"),
                                     "joint Wald test of 4 lead coefficients"),
    honest_did = diag_entry(hi - lo, "failed",
                            sprintf("M=0 CI [%.3f, %.3f]; naive DiD lies outside", lo, hi))),
  flags = list("pretrend_violation"),
  verdict = "not_credible",
  verdict_reason = "Treated districts trend up before 2016; once the trend is extrapolated the effect is indistinguishable from zero."),
  memo_stub(sprintf("Naive DiD %.3f; honest CI at M=0 [%.3f, %.3f]; pre-test p=%.2g.", nv, lo, hi, wt$p)))
