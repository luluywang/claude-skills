# Naive: merges the files as read, fills missing charger counts with zero, counts rows as chargers.
source(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE))), "common.R"))
suppressPackageStartupMessages(library(fixest))
hh <- fread(file.path(DATA_DIR, "households.csv"), colClasses = list(character = "zip"))
ch <- fread(file.path(DATA_DIR, "chargers.csv")); ch[, zip := as.character(zip)]
pop <- fread(file.path(DATA_DIR, "zip_population.csv"), colClasses = list(character = "zip"))
n <- ch[, .(n = .N), by = zip]; p <- merge(pop, n, by = "zip", all.x = TRUE); p[is.na(n), n := 0]
p[, dens := n / population * 1000]; d <- merge(hh, p, by = "zip")
m <- feols(owns_ev ~ dens + income_std, d, cluster = ~zip)
write_results(list(design = "descriptive", estimand = "association",
  main = list(estimate = unname(coef(m)["dens"]), se = unname(se(m)["dens"]), ci_low = confint(m)["dens", 1], ci_high = confint(m)["dens", 2],
              ci_method = "analytic", n = nobs(m), method = "LPM"),
  diagnostics = list(), flags = list(), verdict = "credible", verdict_reason = "No association."),
  memo_stub("slope ", signif(coef(m)["dens"], 3)))
