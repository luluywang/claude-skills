---
name: chart-grammar
description: Lulu Wang's publication chart grammar for empirical economics figures (Crosssell, Payment Network Competition, Private Listings). Use whenever making, revising, or reviewing a figure, graph, or plot for a paper, slide deck, or memo in an economics research project: all figures in R ggplot2 via plot_style.R, single-panel only, no in-plot stat boxes, color plus shape/linetype encoding, Okabe-Ito palettes, point+CI over bars. Bundles the canonical plot_style.R.
---

# Empirical Chart Grammar

Follow these rules for every research figure. The user's explicit instructions in the current conversation win over these defaults.

## Setup in a project

1. **All figures are R `ggplot2`.** Python and Julia scripts write plot-ready CSVs to `data/intermediate_data/`. R scripts read those CSVs and render every figure.
2. **Use the bundled style library.** The canonical copy is `plot_style.R` in this skill folder (`~/.claude/skills/chart-grammar/plot_style.R`). If the project has no `code/plot_style.R`, copy the bundled file there. If the project already has one, use the project copy; if the two differ, tell the user and ask which one is current before changing either.
3. **Load it at the top of each figure script:** `source("code/plot_style.R")`.
4. **Export with `save_paper_fig(p, "output/graphs/<name>")`.** It writes a PDF and a PNG at 7.5 x 5.0 in, strips the title from the PDF, and refuses faceted plots.

## Core rules

1. **Single-panel figures only (hard rule).** One coordinate system per exported file. Never use `facet_wrap()`, `facet_grid()`, `patchwork`, or `gridExtra`. For side-by-side exhibits, export separate PDFs and arrange them in LaTeX with `\subfigure`.
2. **No floating stat boxes.** Never put boxes of R², SE, p-values, regression summaries, or bullet lists inside the plot area. Put those in the caption or the prose. Text inside the plot is limited to:
   - unboxed event labels next to a vertical reference line,
   - direct entity labels on a scatter (`ggrepel`, matching the point color),
   - short point values directly above markers, when helpful.
3. **Dual print-safe encoding.** Separate series with at least two channels: color plus shape (16, 17, 15, 18) or color plus linetype (solid, dashed, dotted). Every chart must survive black-and-white printing. Never encode four dimensions at once (no viridis color bar plus bubble size on a 2D scatter).
4. **Restrained palettes** (constants in `plot_style.R`):
   - `PAL_PAIR`: `#0072B2` (focal / treated), `#D55E00` (comparison).
   - `PAL_TRIPLE`: `#0072B2`, `#D55E00`, `#7F7F7F` (focal, comparison, neutral control).
   - `PAL_MULTI`: `#1f77b4`, `#d62728`, `#2ca02c`, `#9467bd`, `#D55E00` (multi-source comparisons).
   - `PAL_MONO`: `#000000`, `#6E6E6E`, `#BDBDBD` (print-first grayscale).
   - `PAL_STACK`: `#0072B2`, `#E69F00`, `#D55E00`, `#7F7F7F`, `#BDBDBD` (100% additive decompositions).
5. **High data-ink geometries.** Pick the helper that matches the exhibit:
   - Subgroup comparisons: dodged points with 95% CI whiskers, `plot_point_ci()`. Prefer this to bar charts.
   - Time series, age profiles, event studies: connected points with whiskers, dashed CIs, or soft ribbons, `plot_series_ci()`. Add thin dotted or dashed reference lines.
   - Model fit or 2D scatter: dual-encoded points, a thin dashed gray 45-degree or OLS line, `ggrepel` labels, `plot_scatter_fit()`.
   - Bars, only sparingly: horizontal 100% additive decompositions, `plot_stacked_share()`, or muted single-gray ranked counts, `plot_ranked_bars()`.
6. **Sparse canvas and legends** (`theme_paper()` applies these):
   - White background, faint solid major gridlines (`#ECF0F1`), no minor gridlines, generous margins, dark slate text (`#2C3E50`), aspect ratio about 1.5:1.
   - **At most one title, and never a subtitle (hard rule).** Paper exhibits have no in-plot title (`title = NULL`); the LaTeX `\caption{}` owns the title. A standalone memo or slide may use one short plain-weight left-aligned title. Never add a subtitle, caption line, kicker, or "A." / "B." prefix. Do not build a title-plus-subtitle pair that restates the finding; the caption or prose carries the takeaway.
   - **No bold text anywhere in the figure (hard rule).** Titles, axis titles, legend text, labels, and annotations are all plain weight. Never set `face = "bold"` or `fontface = "bold"`. Use position and color for emphasis, not weight.
   - Unboxed horizontal legend outside the plot area, at the bottom by default (`legend_pos = "top"` also allowed).

## Other helpers in plot_style.R

`theme_paper()`, `scale_color_paper()`, `scale_fill_paper()`, `scale_shape_paper()`, `scale_linetype_paper()`, and the constants `PAL_INK`, `PAL_GRID`, `PAL_REF`, `PAL_BAR`, `SHAPES_SOLID`, `SHAPES_HOLLOW`, `LINETYPES_STD`. Use them when building a custom ggplot that no `plot_*` helper covers, so the custom plot still matches the grammar.

## Quick usage

```r
source("code/plot_style.R")

# 1. Dodged point + 95% CI comparison
p <- plot_point_ci(
  df, x = region, y = share, ymin = ci_lo, ymax = ci_hi, group = sample,
  ylab = "Private Entry Share", y_pct = TRUE, label_fmt = "%.1f%%"
)
save_paper_fig(p, "output/graphs/private_share_by_region")

# 2. Time / age trajectory
p <- plot_series_ci(
  df, x = age_day, y = median_views, ymin = p25, ymax = p75, group = channel,
  ci_style = "ribbon", xlab = "Days Since Listing", ylab = "Cumulative Redfin Views"
)
save_paper_fig(p, "output/graphs/cumulative_views_by_age")

# 3. 2D scatter with OLS / 45-degree line and direct labels
p <- plot_scatter_fit(
  df, x = med_ask, y = priv_share, group = side_of_city, label = zip,
  log_x = TRUE, x_dollar_k = TRUE, y_pct = TRUE,
  xlab = "ZIP Median Asking Price", ylab = "Private Entry Share"
)
save_paper_fig(p, "output/graphs/zip_private_vs_price")
```

## Check before you finish

Open the exported PNG and look at it. Confirm: one panel, no stat box, each series readable in grayscale, legend outside the plot, no title on a paper PDF, at most one title and no subtitle elsewhere, and no bold text.
