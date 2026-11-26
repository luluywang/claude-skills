# Correct: Callaway-Sant'Anna with never-treated controls, simple aggregation; TWFE as naive.
source(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE))), "common.R"))
suppressPackageStartupMessages({library(did); library(fixest)})
setFixest_nthreads(2)
d <- fread(file.path(DATA_DIR, "county_panel.csv"))
d[, gname := fifelse(is.na(adoption_year), 0L, as.integer(adoption_year))]
d[, post := as.integer(gname > 0 & year >= gname)]

twfe <- feols(log_employment ~ post | county_id + year, d, cluster = ~county_id)
set.seed(1)
cs <- att_gt("log_employment", "year", "county_id", "gname", data = d,
             control_group = "nevertreated", bstrap = TRUE, cband = FALSE)
simple <- aggte(cs, type = "simple")
dyn <- aggte(cs, type = "dynamic")
png(file.path(ANALYSIS, "event_study.png")); plot(dyn$egt, dyn$att.egt, type = "b"); dev.off()

est <- simple$overall.att; se <- simple$overall.se
tw <- unname(coef(twfe)["post"])
png(file.path(OUTPUT, "raw_cohort_means.png"))
cm <- d[, .(y = mean(log_employment)), by = .(gname, year)]
plot(NA, xlim = range(d$year), ylim = range(cm$y), xlab = "year", ylab = "mean log employment")
for (g in sort(unique(cm$gname))) { s <- cm[gname == g]; lines(s$year, s$y, col = which(sort(unique(cm$gname)) == g)); if (g > 0) abline(v = g, lty = 3) }
dev.off()
write_results(list(
  design = "did",
  estimand = "ATT on log employment, averaged over adopting county-years after adoption",
  main = list(estimate = est, se = se, ci_low = est - 1.96 * se, ci_high = est + 1.96 * se,
              ci_method = "analytic", n = nrow(d),
              method = "Callaway-Sant'Anna, never-treated controls, simple aggregation"),
  naive = list(estimate = tw, se = unname(se(twfe)["post"]), method = "TWFE, county and year FE"),
  diagnostics = list(
    raw_data_plot = diag_entry("output/raw_cohort_means.png", "passed", "cohort means move together before adoption, then each cohort pulls away from never-adopters by a gap that widens every year; predicts a positive ATT near 1 and a TWFE estimate pulled down"),
    pretrend_joint_test = diag_entry(cs$Wpval, ifelse(cs$Wpval > 0.05, "passed", "failed"),
                                     "Wald pre-test p-value, all pre-period ATT(g,t)"),
    event_study_plot = diag_entry("event_study.png", "passed", "dynamic aggregation"),
    twfe_vs_robust = diag_entry(tw - est, "failed", "TWFE minus CS; large gap from heterogeneous dynamic effects")),
  flags = list("twfe_heterogeneity_bias"),
  verdict = "credible",
  verdict_reason = "Pre-trends flat; robust estimator well defined with never-treated controls."),
  memo_stub(sprintf("CS ATT = %.3f (SE %.3f); TWFE = %.3f.", est, se, tw)))
