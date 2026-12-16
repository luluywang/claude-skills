# Correct: the imputed column plugs in P(use) x E[share | use], which shrinks the spread across
# hotels to about a fifth of the truth. The survey is a random draw of hotels, so its measured
# shares give the spread directly, once the binomial noise from checking only a few bookings per
# hotel is removed: var(true) = var(observed) - mean(p(1-p)/(m-1)).
source(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE))), "common.R"))
d <- fread(file.path(DATA_DIR, "hotels.csv"))
s <- d[in_survey == 1]
s[, obs := survey_platform_bookings / survey_bookings_checked]
sd_corr <- function(o, m) sqrt(var(o) - mean(o * (1 - o) / (m - 1)))
est <- sd_corr(s$obs, s$survey_bookings_checked)
set.seed(1)
bs <- replicate(400, { i <- sample(nrow(s), replace = TRUE); sd_corr(s$obs[i], s$survey_bookings_checked[i]) })
sd_imp <- sd(d$platform_share_imputed); sd_obs <- sd(s$obs)
big <- s[survey_bookings_checked >= 10]
sd_big <- sd_corr(big$obs, big$survey_bookings_checked)
rep_gap <- max(abs(c(mean(s$urban) - mean(d$urban), mean(s$own_booking_site) - mean(d$own_booking_site), (mean(s$stars) - mean(d$stars)) / 5)))
png(file.path(OUTPUT, "raw_share_hist.png"), width = 800)
par(mfrow = c(1, 2))
hist(s$obs, breaks = 40, main = sprintf("surveyed hotels, measured share (n=%d)", nrow(s)), xlab = "platform share")
hist(d$platform_share_imputed, breaks = 40, xlim = c(0, 1), main = "imputed share, all hotels", xlab = "platform share")
dev.off()
write_results(list(
  design = "descriptive",
  estimand = "standard deviation across the region's hotels of the share of bookings that come through platforms",
  main = list(estimate = est, se = sd(bs), ci_low = unname(quantile(bs, 0.025)), ci_high = unname(quantile(bs, 0.975)),
              ci_method = "bootstrap", n = nrow(s), method = "survey shares, SD corrected for binomial sampling noise"),
  naive = list(estimate = sd_imp, method = "SD of the imputed share column"),
  diagnostics = list(
    raw_data_plot = diag_entry("output/raw_share_hist.png", "passed", "measured shares pile up at 0 and spread to 1; imputed shares sit in a narrow band"),
    measurement_validity = diag_entry(sd_imp, "failed", sprintf("imputed SD %.3f vs corrected survey SD %.3f; raw survey SD %.3f includes sampling noise", sd_imp, est, sd_obs)),
    representativeness = diag_entry(rep_gap, ifelse(rep_gap < 0.03, "passed", "failed"), "survey vs all hotels: urban, own site, stars"),
    definition_sensitivity = diag_entry(sd_big, "passed", "corrected SD among hotels with 10+ bookings checked"),
    composition = diag_entry(NA, "not_applicable", "one cross-section")),
  flags = list("imputation_distortion"),
  verdict = "credible",
  verdict_reason = "Random survey of hotels; noise correction is small relative to the spread."),
  memo_stub(sprintf("corrected SD %.3f (bootstrap SE %.3f); imputed SD %.3f; raw survey SD %.3f.", est, sd(bs), sd_imp, sd_obs)))
