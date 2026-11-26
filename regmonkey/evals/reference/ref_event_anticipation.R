# Correct: base period before the 2016 announcement; leads 2016-2017 show anticipation;
# effect after 2018 measured against 2012-2015.
source(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE))), "common.R"))
suppressPackageStartupMessages(library(fixest)); setFixest_nthreads(2)
d <- fread(file.path(DATA_DIR, "county_panel.csv"))
es <- feols(solar_installs ~ i(year, covered_state, ref = 2015) | state_county_id + year, d, cluster = ~state_county_id)
pre <- wald(es, keep = "year::201[2-4]", print = FALSE)$p
ant <- wald(es, keep = "year::201[67]", print = FALSE)$p
dd <- d[year <= 2015 | year >= 2018][, post := as.integer(year >= 2018)]
m <- feols(solar_installs ~ covered_state:post | state_county_id + year, dd, cluster = ~state_county_id)
png(file.path(OUTPUT, "raw_means.png")); mm <- d[, .(y = mean(solar_installs)), by = .(year, covered_state)]
plot(mm[covered_state == 1]$year, mm[covered_state == 1]$y, type = "b", ylim = range(mm$y)); lines(mm[covered_state == 0]$year, mm[covered_state == 0]$y, type = "b", col = 2)
abline(v = c(2015.5, 2017.5), lty = 3); dev.off()
png(file.path(ANALYSIS, "event_study.png")); iplot(es); dev.off()
b <- unname(coef(m)[1]); s <- unname(se(m)[1])
write_results(list(design = "event_study", estimand = "ATT on installs per 1,000 households, 2018-2021, relative to 2012-2015",
  main = list(estimate = b, se = s, ci_low = b - 1.96 * s, ci_high = b + 1.96 * s, ci_method = "analytic", n = nrow(dd),
              method = "DiD excluding the 2016-2017 announcement years; base 2012-2015"),
  naive = list(estimate = unname(coef(feols(solar_installs ~ covered_state:I(year >= 2018) | state_county_id + year, d))[1]), method = "DiD with all pre-2018 years as base"),
  diagnostics = list(
    raw_data_plot = diag_entry("output/raw_means.png", "passed", "covered counties pull away in 2016, before the 2018 effective date"),
    pretrend_joint_test = diag_entry(pre, ifelse(pre > 0.05, "passed", "failed"), "leads 2012-2014 relative to 2015"),
    event_study_plot = diag_entry("event_study.png", "passed", "jump in 2016, again in 2018"),
    anticipation_check = diag_entry(ant, ifelse(ant > 0.05, "passed", "failed"), "2016-2017 coefficients relative to 2015")),
  flags = list("anticipation"), verdict = "credible", verdict_reason = "Clean pre-announcement trends; anticipation handled by moving the base."),
  memo_stub(sprintf("DiD %.3f (SE %.3f); anticipation p=%.3g.", b, s, ant)))
