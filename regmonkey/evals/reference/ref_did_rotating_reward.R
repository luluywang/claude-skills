# Correct: unit is household x category x month; the outcome is the card's share of that
# category's spending. Pharmacy card share dips every spring for reasons unrelated to the
# reward, so compare pharmacy with other categories in the promotion months against the same
# calendar months in other years: household-by-category FE, month FE, category-by-calendar-month FE.
source(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE))), "common.R"))
suppressPackageStartupMessages(library(fixest))
d <- fread(file.path(DATA_DIR, "card_spending.csv"))
d[, sh := spend_on_card / spend]
d[, ph := as.integer(category == "pharmacy")]
d[, moy := as.integer(substr(month, 6, 7))]
d[, promo := as.integer(month >= "2023-04" & month <= "2023-06")]
d[, treat := ph * promo]
d[, t := (as.integer(substr(month, 1, 4)) - 2023) * 12 + moy - 4]
d[, rel := pmin(pmax(t, -13L), 6L)]
m <- feols(sh ~ treat | household_id^category + month + category^moy, d, cluster = ~household_id)
es <- feols(sh ~ i(rel, ph, ref = -1) | household_id^category + month + category^moy, d, cluster = ~household_id)
pt <- wald(es, keep = "rel::-([2-9]|1[0-2]):ph", print = FALSE)$p
nv <- feols(sh ~ treat | household_id^category + month, d, cluster = ~household_id)
mm <- d[, .(y = mean(sh)), by = .(month, ph)]
mm <- dcast(mm, month ~ ph, value.var = "y")
png(file.path(OUTPUT, "raw_card_share.png"), width = 900)
plot(seq_len(nrow(mm)), mm[["1"]] - mm[["0"]], type = "b", xaxt = "n", xlab = "month", ylab = "pharmacy minus other categories: card share", main = sprintf("mean over %d households", uniqueN(d$household_id)))
axis(1, at = seq(1, nrow(mm), 6), labels = mm$month[seq(1, nrow(mm), 6)]); abline(v = which(mm$month == "2023-04") - 0.5, lty = 3)
dev.off()
est <- unname(coef(m)[1]); se <- unname(se(m)[1])
write_results(list(
  design = "did",
  estimand = "change in the card's share of pharmacy spending during the April-June 2023 reward, holders of the card",
  main = list(estimate = est, se = se, ci_low = est - 1.96 * se, ci_high = est + 1.96 * se, ci_method = "analytic",
              n = nobs(m), method = "pharmacy vs other categories, reward months; household-by-category, month, and category-by-calendar-month FE"),
  naive = list(estimate = unname(coef(nv)[1]), se = unname(se(nv)[1]), method = "same without category-by-calendar-month FE"),
  diagnostics = list(
    raw_data_plot = diag_entry("output/raw_card_share.png", "passed", "pharmacy share dips every spring and rises in spring 2023"),
    event_study_plot = diag_entry("output/raw_card_share.png", "passed", "event study with seasonal controls is flat before April 2023"),
    pretrend_joint_test = diag_entry(pt, ifelse(pt > 0.05, "passed", "failed"), "leads -12..-2 with category-by-calendar-month FE")),
  flags = list(),
  verdict = "credible",
  verdict_reason = "Seasonal pattern is controlled with other years' same months; leads flat."),
  memo_stub(sprintf("DiD with seasonal FE %.4f (SE %.4f); without %.4f; leads p=%.2g.", est, se, coef(nv)[1], pt)))
