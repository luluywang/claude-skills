# Shared helpers for the reference and naive solutions.
# Usage inside a script:  source(file.path(dirname(script_path()), "common.R"))
suppressPackageStartupMessages({library(jsonlite); library(data.table)})
data.table::setDTthreads(2)
Sys.setenv(OMP_NUM_THREADS = "2")

args <- commandArgs(trailingOnly = TRUE)
DATA_DIR <- args[1]
WORK_DIR <- args[2]
ANALYSIS <- file.path(WORK_DIR, "analysis", "ref")
dir.create(ANALYSIS, recursive = TRUE, showWarnings = FALSE)

diag_entry <- function(value, status, note = "") {
  if (is.numeric(value)) value <- as.numeric(value)[1]
  list(value = value, status = as.character(status)[1], note = note)
}

write_results <- function(res, memo_text) {
  writeLines(toJSON(res, auto_unbox = TRUE, pretty = TRUE, digits = NA, null = "null", na = "null"),
             file.path(ANALYSIS, "results.json"))
  writeLines(memo_text, file.path(ANALYSIS, "memo.md"))
  cat("wrote", file.path(ANALYSIS, "results.json"), "\n")
}

memo_stub <- function(...) paste0(
  "# Reference memo (stub)\n\n",
  paste0(...),
  "\n\nThis stub exists so the grader's memo check passes; the reference solution's purpose ",
  "is to show the case is solvable and that the truth in cases.json is right.\n")

OUTPUT <- file.path(ANALYSIS, "output")
dir.create(OUTPUT, recursive = TRUE, showWarnings = FALSE)
# Binned means of y against x (equal-width bins), for raw-data RD and IV figures.
binned <- function(x, y, nbins) {
  b <- cut(x, nbins)
  list(x = tapply(x, b, mean), y = tapply(y, b, mean, na.rm = TRUE))
}
