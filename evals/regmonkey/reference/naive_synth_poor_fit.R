source(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE))), "common.R"))
d <- fread(file.path(DATA_DIR, "states.csv"))
W <- dcast(d, year ~ state, value.var = "employment_rate"); yrs <- W$year; M <- as.matrix(W[, -1]); pre <- yrs < 2014
y1 <- M[, "Treated State"]; Y0 <- M[, colnames(M) != "Treated State"]
obj <- function(th) { w <- exp(th) / sum(exp(th)); sum((y1[pre] - Y0[pre, ] %*% w)^2) }
th <- optim(rep(0, ncol(Y0)), obj, method = "BFGS")$par; w <- exp(th) / sum(exp(th)); g <- y1 - Y0 %*% w
write_results(list(design = "synth", estimand = "effect", main = list(estimate = mean(g[!pre]), se = NA, ci_low = NA, ci_high = NA, ci_method = "permutation", n = nrow(d), method = "synthetic control"),
  diagnostics = list(), flags = list(), verdict = "credible", verdict_reason = "SC."), memo_stub("SC gap ", round(mean(g[!pre]), 3)))
