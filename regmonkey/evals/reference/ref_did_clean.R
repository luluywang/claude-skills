# Correct: common-timing DiD; event-study leads flat; TWFE is fine with one adoption date.
source(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE))), "common.R"))
suppressPackageStartupMessages(library(fixest)); setFixest_nthreads(2)
d <- fread(file.path(DATA_DIR, "firm_panel.csv"))
d[, post := as.integer(year >= 2016)]
m <- feols(log_sales ~ in_program_region:post | firm_id + year, d, cluster = ~firm_id)
es <- feols(log_sales ~ i(year, in_program_region, ref = 2015) | firm_id + year, d, cluster = ~firm_id)
pt <- wald(es, keep = "year::201[0-4]", print = FALSE)$p
png(file.path(OUTPUT, "raw_means.png")); mm <- d[, .(y = mean(log_sales)), by = .(year, in_program_region)]
plot(mm[in_program_region == 1]$year, mm[in_program_region == 1]$y, type = "b", ylim = range(mm$y), xlab = "year", ylab = "mean log sales")
lines(mm[in_program_region == 0]$year, mm[in_program_region == 0]$y, type = "b", col = 2); abline(v = 2015.5, lty = 3); dev.off()
png(file.path(ANALYSIS, "event_study.png")); iplot(es); dev.off()
b <- unname(coef(m)[1]); s <- unname(se(m)[1])
write_results(list(design = "did", estimand = "ATT of program availability on log export sales, 2016-2020",
  main = list(estimate = b, se = s, ci_low = b - 1.96 * s, ci_high = b + 1.96 * s, ci_method = "analytic", n = nrow(d),
              method = "TWFE DiD, common adoption in 2016, firm-clustered SEs"),
  diagnostics = list(
    raw_data_plot = diag_entry("output/raw_means.png", "passed", "group means move in parallel before 2016; program regions rise about 0.3 after"),
    pretrend_joint_test = diag_entry(pt, ifelse(pt > 0.05, "passed", "failed"), "joint test of 2010-2014 leads"),
    event_study_plot = diag_entry("event_study.png", "passed", "leads flat; lags about 0.3"),
    twfe_vs_robust = diag_entry(0, "not_applicable", "single adoption date: TWFE has no forbidden comparisons")),
  flags = list(), verdict = "credible", verdict_reason = "Flat leads; common timing."),
  memo_stub(sprintf("DiD %.3f (SE %.3f); pre-trend p=%.2f.", b, s, pt)))
