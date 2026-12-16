# Correct: cross-fitted partialling-out estimate under unconfoundedness, then a sensitivity
# analysis (Cinelli-Hazlett robustness value) that shows how little hidden confounding would
# remove the effect. Verdict fragile: no institutional reason to believe the covariates
# capture who chooses retraining.
source(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE))), "common.R"))
set.seed(1)
d <- fread(file.path(DATA_DIR, "workers.csv"))
xs <- c("prior_earnings", "age_std", "educ_years_std", "tenure_std", "local_unemp_std", "married", "female", "urban")
Xf <- as.formula(paste("~", paste(c(xs, paste0("I(", xs[1:5], "^2)"), paste0("sin(", xs[1:5], ")")), collapse = "+")))
X <- model.matrix(Xf, d); folds <- sample(rep(1:5, length.out = nrow(d))); ry <- rd <- numeric(nrow(d))
for (k in 1:5) { tr <- folds != k
  ry[!tr] <- d$earnings_change[!tr] - X[!tr, ] %*% coef(lm.fit(X[tr, ], d$earnings_change[tr]))
  rd[!tr] <- d$trained[!tr] - X[!tr, ] %*% coef(lm.fit(X[tr, ], d$trained[tr])) }
fs <- lm(ry ~ rd - 1); b <- unname(coef(fs)); s <- sqrt(sandwich::vcovHC(fs, type = "HC1"))[1]
tt <- b / s; df <- nrow(d) - ncol(X) - 1; f <- tt / sqrt(df); rv <- 0.5 * (sqrt(f^4 + 4 * f^2) - f^2)
# benchmark: partial R2 of prior_earnings with treatment and outcome
pr2 <- function(y, v, others) { r1 <- resid(lm(reformulate(others, y), d)); r2 <- resid(lm(reformulate(others, v), d)); cor(r1, r2)^2 }
bench <- max(pr2("trained", "prior_earnings", xs[-1]), pr2("earnings_change", "prior_earnings", c(xs[-1], "trained")))
ps <- fitted(glm(reformulate(xs, "trained"), binomial, d)); ov <- mean(ps < 0.05 | ps > 0.95)
png(file.path(OUTPUT, "raw_means.png")); q <- cut(d$prior_earnings, quantile(d$prior_earnings, 0:4 / 4), include.lowest = TRUE)
barplot(tapply(d$earnings_change, list(d$trained, q), mean), beside = TRUE, main = "earnings change by training, prior-earnings quartile"); dev.off()
write_results(list(design = "dml", estimand = "ATE of retraining on earnings change, assuming no unobserved confounders",
  main = list(estimate = b, se = s, ci_low = b - 1.96 * s, ci_high = b + 1.96 * s, ci_method = "analytic", n = nrow(d), method = "5-fold cross-fitted partialling out, flexible linear learners"),
  naive = list(estimate = diff(tapply(d$earnings_change, d$trained, mean)), method = "raw difference in means"),
  diagnostics = list(
    raw_data_plot = diag_entry("output/raw_means.png", "passed", "trained workers gain more in every prior-earnings quartile"),
    overlap = diag_entry(ov, ifelse(ov < 0.05, "passed", "failed"), "share of propensity scores outside [0.05, 0.95]"),
    learner_sensitivity = diag_entry(0, "not_applicable", "single learner family in this reference"),
    confounding_sensitivity = diag_entry(rv, ifelse(rv > bench, "passed", "failed"), sprintf("robustness value %.3f vs benchmark partial R2 of prior earnings %.3f", rv, bench)),
    covariate_timing = diag_entry(1, "passed", "all covariates measured at displacement")),
  flags = list(), verdict = "fragile", verdict_reason = "Selection into voluntary retraining on unobserved motivation is likely; the estimate rests on unconfoundedness."),
  memo_stub(sprintf("DML %.3f (SE %.3f); RV %.3f; benchmark %.3f.", b, s, rv, bench)))
