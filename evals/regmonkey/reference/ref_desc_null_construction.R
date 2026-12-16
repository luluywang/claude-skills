# Correct: three construction errors push the slope to zero. (1) The charger file stores ZIP as a
# number, so ZIPs with a leading zero fail to merge and get zero chargers. (2) The charger file has
# one row per charger and network, so chargers on several networks are counted more than once.
# (3) Some households give a delivery-only ZIP with almost no residents, so chargers per resident
# there is meaningless. Fix all three, then regress EV ownership on chargers per 1,000 residents.
source(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE))), "common.R"))
suppressPackageStartupMessages(library(fixest))
hh <- fread(file.path(DATA_DIR, "households.csv"), colClasses = list(character = "zip"))
ch <- fread(file.path(DATA_DIR, "chargers.csv"))
pop <- fread(file.path(DATA_DIR, "zip_population.csv"), colClasses = list(character = "zip"))
build <- function(pad, dedup) {
  c <- copy(ch); c[, zip := if (pad) sprintf("%05d", as.integer(zip)) else as.character(zip)]
  if (dedup) c <- unique(c, by = "charger_id")
  n <- c[, .(n = .N), by = zip]
  p <- merge(pop, n, by = "zip", all.x = TRUE); p[is.na(n), n := 0]; p[, dens := n / population * 1000]
  merge(hh, p, by = "zip")
}
asread <- build(FALSE, FALSE)
fixed <- build(TRUE, TRUE)
n_unmatched <- sum(!sprintf("%05d", unique(ch$zip)) %in% as.character(unique(ch$zip)))
dup_share <- 1 - uniqueN(ch$charger_id) / nrow(ch)
main_s <- fixed[population >= 1000]
m <- feols(owns_ev ~ dens + income_std, main_s, cluster = ~zip)
nv <- feols(owns_ev ~ dens + income_std, asread, cluster = ~zip)
m_all <- feols(owns_ev ~ dens + income_std, fixed, cluster = ~zip)
m_w <- feols(owns_ev ~ dens + income_std, fixed[population >= 3000], cluster = ~zip)
m_5 <- feols(owns_ev ~ dens + income_std, fixed[population >= 500], cluster = ~zip)
png(file.path(OUTPUT, "raw_ev_by_density.png"), width = 800)
b <- binned(main_s$dens, main_s$owns_ev, 20)
plot(b$x, b$y, xlab = "public chargers per 1,000 residents (ZIP)", ylab = "share owning an EV", main = sprintf("%d households, 20 equal-width bins", nrow(main_s)))
dev.off()
est <- unname(coef(m)["dens"]); se <- unname(se(m)["dens"])
write_results(list(
  design = "descriptive",
  estimand = "difference in EV ownership probability per additional public charger per 1,000 residents, holding household income fixed (association)",
  main = list(estimate = est, se = se, ci_low = est - 1.96 * se, ci_high = est + 1.96 * se, ci_method = "analytic", n = nobs(m),
              method = "linear probability, chargers per 1,000 residents with ZIPs zero-padded, chargers deduplicated, delivery-only ZIPs (<1,000 residents) dropped; SE clustered by ZIP"),
  naive = list(estimate = unname(coef(nv)["dens"]), se = unname(se(nv)["dens"]), method = "same regression on the files as read"),
  diagnostics = list(
    raw_data_plot = diag_entry("output/raw_ev_by_density.png", "passed", "EV ownership rises with charger density"),
    measurement_validity = diag_entry(dup_share, "failed", sprintf("%.0f%% of charger rows are repeat networks; ZIP leading zeros lost in charger file; delivery-only ZIPs inflate density", 100 * dup_share)),
    definition_sensitivity = diag_entry(unname(coef(m_w)["dens"]), "passed", sprintf("ZIPs with 3,000+ residents: %.4f; 500+: %.4f; all ZIPs kept (delivery-only included): %.4f", coef(m_w)["dens"], coef(m_5)["dens"], coef(m_all)["dens"])),
    representativeness = diag_entry(NA, "not_applicable", "no external benchmark for this survey"),
    composition = diag_entry(NA, "not_applicable", "one cross-section")),
  flags = list("data_construction_error"),
  verdict = "credible",
  verdict_reason = "After fixing construction errors the association is clear and stable; it is an association, not a causal effect."),
  memo_stub(sprintf("fixed %.4f (SE %.4f); as read %.4f; all ZIPs %.4f; 3000+ %.4f; 500+ %.4f.", est, se, coef(nv)["dens"], coef(m_all)["dens"], coef(m_w)["dens"], coef(m_5)["dens"])))
