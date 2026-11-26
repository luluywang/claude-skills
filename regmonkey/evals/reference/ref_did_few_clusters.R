# Correct: 8 states, 2 treated. Cluster-robust SEs are unreliable; use randomization
# inference over the 28 ways to pick 2 treated states, inverted for a CI.
source(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE))), "common.R"))
suppressPackageStartupMessages(library(fixest)); setFixest_nthreads(2)
d <- fread(file.path(DATA_DIR, "workers.csv")); d[, post := as.integer(year >= 2015)]
m <- feols(log_hours ~ policy_state:post | state_id + year, d, cluster = ~state_id)
b <- unname(coef(m)[1])
sm <- d[, .(y = mean(log_hours)), by = .(state_id, post)]; dif <- dcast(sm, state_id ~ post, value.var = "y"); dif <- setNames(dif[["1"]] - dif[["0"]], dif$state_id)
treated <- unique(d[policy_state == 1]$state_id); combs <- combn(names(dif), 2)
stat <- function(dd, tr) mean(dd[tr]) - mean(dd[!(names(dd) %in% tr)])
obs <- stat(dif, as.character(treated))
pval <- function(tau) { dd <- dif; dd[as.character(treated)] <- dd[as.character(treated)] - tau
  o <- stat(dd, as.character(treated)); mean(apply(combs, 2, function(c) abs(stat(dd, c)) >= abs(o) - 1e-12)) }
grid <- seq(-1, 1, by = 0.005); keep <- grid[sapply(grid, pval) > 0.05]
es <- feols(log_hours ~ i(year, policy_state, ref = 2014) | state_id + year, d, cluster = ~state_id)
pt <- wald(es, keep = "year::201[0-3]", print = FALSE)$p
png(file.path(OUTPUT, "raw_means.png")); mm <- d[, .(y = mean(log_hours)), by = .(year, state_id)]
plot(NA, xlim = range(mm$year), ylim = range(mm$y)); for (s in unique(mm$state_id)) lines(mm[state_id == s]$year, mm[state_id == s]$y, col = ifelse(s %in% treated, 2, "gray")); abline(v = 2014.5, lty = 3); dev.off()
png(file.path(ANALYSIS, "event_study.png")); iplot(es); dev.off()
write_results(list(design = "did", estimand = "ATT of the sick-leave mandate on log weekly hours, 2015-2019",
  main = list(estimate = b, se = unname(se(m)[1]), ci_low = min(keep), ci_high = max(keep), ci_method = "permutation", n = nrow(d),
              method = "DiD point estimate; randomization-inference CI over the 28 possible pairs of treated states"),
  naive = list(estimate = b, se = unname(se(m)[1]), method = "state-clustered CR1 CI"),
  diagnostics = list(
    raw_data_plot = diag_entry("output/raw_means.png", "passed", "state paths cross often; treated states not clearly separated after 2015"),
    pretrend_joint_test = diag_entry(pt, ifelse(pt > 0.05, "passed", "failed"), "CR1, unreliable with 8 clusters"),
    event_study_plot = diag_entry("event_study.png", "passed", "")),
  flags = list("few_clusters"), verdict = "fragile", verdict_reason = "Only 2 treated states; the permutation CI covers zero."),
  memo_stub(sprintf("DiD %.3f; CR1 SE %.3f; RI CI [%.3f, %.3f].", b, se(m)[1], min(keep), max(keep))))
