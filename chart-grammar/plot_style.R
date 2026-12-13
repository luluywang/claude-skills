# ==============================================================================
# code/plot_style.R
# Canonical Grammar of Graphics Library (Crosssell / Payment Network Competition)
#
# Conventions encoded:
#   - Strictly single-panel figures (one coordinate system per exported file).
#   - Print-safe dual encoding (color + shape, or color + linetype).
#   - Sparse theme_minimal() canvas: white background, faint solid major grid
#     (#ECF0F1), no minor grid, generous margins, no floating stat boxes.
#   - Unboxed horizontal legend at bottom (default) or top.
#   - Plot titles blank by default (LaTeX \caption owns paper titles); pass
#     title = TRUE for standalone memos/reports (one plain-weight left title).
#
# Usage:
#   source("code/plot_style.R")
#   p <- plot_point_ci(df, x = region, y = share, ymin = lo, ymax = hi,
#                      group = sample, ylab = "Private Entry Share", y_pct = TRUE)
#   save_paper_fig(p, "output/graphs/my_chart")
# ==============================================================================

suppressPackageStartupMessages({
  library(ggplot2)
  library(scales)
})

# --- Colorblind-Safe & Print-Safe Palettes ------------------------------------

PAL_INK   <- "#2C3E50"
PAL_GRID  <- "#ECF0F1"
PAL_REF   <- "#8C96A0"
PAL_BAR   <- "#BDBDBD"

# Two-series focal vs. comparison (Crosssell MRI / Walmart style)
PAL_PAIR   <- c("#0072B2", "#D55E00")

# Three-series focal + comparison + neutral control (Crosssell CapOne style)
PAL_TRIPLE <- c("#0072B2", "#D55E00", "#7F7F7F")

# Multi-dataset comparison (Crosssell SCF / MRI / Prolific / NHCS style)
PAL_MULTI  <- c("#1f77b4", "#d62728", "#2ca02c", "#9467bd", "#D55E00")

# Monochrome / print-first (Payment Network Competition style)
PAL_MONO   <- c("#000000", "#6E6E6E", "#BDBDBD")

# 100% additive decomposition stack (Crosssell profit decomposition style)
PAL_STACK  <- c("#0072B2", "#E69F00", "#D55E00", "#7F7F7F", "#BDBDBD")

SHAPES_SOLID  <- c(16, 17, 15, 18, 3, 4)   # circle, triangle, square, diamond
SHAPES_HOLLOW <- c(1, 0, 2, 5)             # hollow circle, square, triangle, diamond
LINETYPES_STD <- c("solid", "dashed", "dotted", "dotdash")

# --- Core Theme ---------------------------------------------------------------

theme_paper <- function(base_size = 14,
                        grid = c("both", "y", "x", "none"),
                        axes = c("minimal", "classic"),
                        title = FALSE,
                        legend_pos = c("bottom", "top", "none"),
                        x_angle = 0) {
  grid <- match.arg(grid)
  axes <- match.arg(axes)
  legend_pos <- match.arg(legend_pos)

  hjust_x <- if (x_angle == 0) 0.5 else 1
  vjust_x <- if (x_angle == 0) 0.5 else 1

  th <- theme_minimal(base_size = base_size) +
    theme(
      text = element_text(color = PAL_INK),
      axis.text.x = element_text(
        color = PAL_INK, size = base_size * 0.78,
        angle = x_angle, hjust = hjust_x, vjust = vjust_x,
        margin = margin(t = 6)
      ),
      axis.text.y = element_text(
        color = PAL_INK, size = base_size * 0.78,
        margin = margin(r = 6)
      ),
      axis.title.x = element_text(
        color = PAL_INK, face = "plain", size = base_size * 0.90,
        margin = margin(t = 10)
      ),
      axis.title.y = element_text(
        color = PAL_INK, face = "plain", size = base_size * 0.90,
        margin = margin(r = 10)
      ),
      panel.grid.minor = element_blank(),
      panel.grid.major.x = if (grid %in% c("both", "x")) {
        element_line(color = PAL_GRID, linewidth = 0.55)
      } else {
        element_blank()
      },
      panel.grid.major.y = if (grid %in% c("both", "y")) {
        element_line(color = PAL_GRID, linewidth = 0.55)
      } else {
        element_blank()
      },
      axis.line = if (axes == "classic") {
        element_line(color = PAL_INK, linewidth = 0.5)
      } else {
        element_blank()
      },
      axis.ticks = element_blank(),
      legend.position = legend_pos,
      legend.location = "plot",
      legend.direction = "horizontal",
      legend.background = element_blank(),
      legend.key = element_blank(),
      legend.title = element_blank(),
      legend.text = element_text(color = PAL_INK, size = base_size * 0.78),
      legend.margin = margin(t = 6, b = 4),
      plot.title = if (isTRUE(title)) {
        element_text(
          color = "#111111", face = "plain", size = base_size * 1.06,
          hjust = 0, margin = margin(b = 12)
        )
      } else {
        element_blank()
      },
      plot.title.position = "panel",
      plot.subtitle = element_blank(),
      plot.caption = element_blank(),
      plot.background = element_rect(fill = "white", color = NA),
      panel.background = element_rect(fill = "white", color = NA),
      plot.margin = margin(t = 16, r = 20, b = 14, l = 16)
    )
  th
}

# --- Scale Helpers ------------------------------------------------------------

scale_color_paper <- function(palette = PAL_PAIR, name = NULL, ...) {
  scale_color_manual(values = palette, name = name, ...)
}

scale_fill_paper <- function(palette = PAL_STACK, name = NULL, ...) {
  scale_fill_manual(values = palette, name = name, ...)
}

scale_shape_paper <- function(shapes = SHAPES_SOLID, name = NULL, ...) {
  scale_shape_manual(values = shapes, name = name, ...)
}

scale_linetype_paper <- function(linetypes = LINETYPES_STD, name = NULL, ...) {
  scale_linetype_manual(values = linetypes, name = name, ...)
}

# --- High-Level Single-Panel Builders -----------------------------------------

#' Dodged point-and-whisker comparison across discrete categories
#' (Crosssell mri_cc_given_checking / cross_holding_overall style).
plot_point_ci <- function(data, x, y, ymin = NULL, ymax = NULL, group = NULL,
                          xlab = NULL, ylab = "", title = NULL,
                          palette = PAL_PAIR, shapes = SHAPES_SOLID,
                          y_pct = FALSE, y_limits = NULL,
                          dodge = 0.5, point_size = 4.0,
                          label_fmt = NULL, x_angle = 0,
                          coord_flip_bars = FALSE, legend_pos = "bottom") {
  has_group <- !is.null(substitute(group))
  has_ci <- !is.null(substitute(ymin)) && !is.null(substitute(ymax))

  if (has_group) {
    p <- ggplot(data, aes(x = {{ x }}, y = {{ y }}, color = {{ group }}, shape = {{ group }}))
    pos <- position_dodge(width = dodge)
  } else {
    p <- ggplot(data, aes(x = {{ x }}, y = {{ y }}))
    pos <- "identity"
  }

  if (has_ci) {
    if (has_group) {
      p <- p + geom_errorbar(aes(ymin = {{ ymin }}, ymax = {{ ymax }}),
                             width = 0.16, linewidth = 0.75, alpha = 0.75, position = pos)
    } else {
      p <- p + geom_errorbar(aes(ymin = {{ ymin }}, ymax = {{ ymax }}),
                             width = 0.16, linewidth = 0.75, alpha = 0.75, color = palette[1])
    }
  }

  if (has_group) {
    p <- p + geom_point(size = point_size, alpha = 0.92, position = pos) +
      scale_color_paper(palette) +
      scale_shape_paper(shapes)
  } else {
    p <- p + geom_point(size = point_size, alpha = 0.92, color = palette[1], shape = shapes[1])
  }

  if (!is.null(label_fmt)) {
    if (has_ci && !coord_flip_bars) {
      p <- p + geom_text(
        aes(y = {{ ymax }}, label = sprintf(label_fmt, {{ y }} * ifelse(y_pct, 100, 1))),
        vjust = -0.55, hjust = 0.5,
        size = 3.4, show.legend = FALSE, position = pos
      )
    } else {
      p <- p + geom_text(
        aes(label = sprintf(label_fmt, {{ y }} * ifelse(y_pct, 100, 1))),
        vjust = if (coord_flip_bars) 0.5 else -1.4,
        hjust = if (coord_flip_bars) -0.35 else 0.5,
        size = 3.4, show.legend = FALSE, position = pos
      )
    }
  }

  if (y_pct) {
    p <- p + scale_y_continuous(labels = percent_format(accuracy = 1), limits = y_limits)
  } else if (!is.null(y_limits)) {
    p <- p + scale_y_continuous(limits = y_limits)
  }

  p <- p + labs(x = xlab, y = ylab, title = title) +
    theme_paper(
      grid = if (coord_flip_bars) "x" else "both",
      title = !is.null(title),
      legend_pos = if (has_group) legend_pos else "none",
      x_angle = x_angle
    )

  if (coord_flip_bars) p <- p + coord_flip()
  p
}

#' Time series / age trajectory / event study with dual encoding & uncertainty
#' (Crosssell capone_deposit_share / PNC event study style).
plot_series_ci <- function(data, x, y, ymin = NULL, ymax = NULL, group = NULL,
                           ci_style = c("errorbar", "ribbon", "dashed", "none"),
                           xlab = "", ylab = "", title = NULL,
                           palette = PAL_TRIPLE, shapes = SHAPES_SOLID,
                           linetypes = LINETYPES_STD,
                           y_pct = FALSE, y_limits = NULL,
                           hline = NULL, vline = NULL, vline_label = NULL,
                           axes = "classic", legend_pos = "bottom") {
  ci_style <- match.arg(ci_style)
  has_group <- !is.null(substitute(group))
  has_ci <- !is.null(substitute(ymin)) && !is.null(substitute(ymax)) && ci_style != "none"

  if (has_group) {
    p <- ggplot(data, aes(x = {{ x }}, y = {{ y }}, color = {{ group }},
                          shape = {{ group }}, linetype = {{ group }}, group = {{ group }}))
  } else {
    p <- ggplot(data, aes(x = {{ x }}, y = {{ y }}, group = 1))
  }

  if (!is.null(hline)) {
    p <- p + geom_hline(yintercept = hline, color = PAL_REF, linewidth = 0.6, linetype = "dotted")
  }
  if (!is.null(vline)) {
    p <- p + geom_vline(xintercept = vline, color = PAL_REF, linewidth = 0.6, linetype = "dashed")
  }

  if (has_ci) {
    if (ci_style == "ribbon") {
      if (has_group) {
        p <- p + geom_ribbon(aes(ymin = {{ ymin }}, ymax = {{ ymax }}, fill = {{ group }}),
                             alpha = 0.14, color = NA, show.legend = FALSE) +
          scale_fill_paper(palette)
      } else {
        p <- p + geom_ribbon(aes(ymin = {{ ymin }}, ymax = {{ ymax }}),
                             alpha = 0.14, fill = palette[1], color = NA)
      }
    } else if (ci_style == "errorbar") {
      if (has_group) {
        p <- p + geom_errorbar(aes(ymin = {{ ymin }}, ymax = {{ ymax }}),
                               width = 0.15, linewidth = 0.65, alpha = 0.72, linetype = "solid")
      } else {
        p <- p + geom_errorbar(aes(ymin = {{ ymin }}, ymax = {{ ymax }}),
                               width = 0.15, linewidth = 0.65, alpha = 0.75, color = PAL_REF)
      }
    } else if (ci_style == "dashed") {
      p <- p +
        geom_line(aes(y = {{ ymin }}), linetype = "dashed", linewidth = 0.65, show.legend = FALSE) +
        geom_line(aes(y = {{ ymax }}), linetype = "dashed", linewidth = 0.65, show.legend = FALSE)
    }
  }

  if (has_group) {
    p <- p + geom_line(linewidth = 0.95) + geom_point(size = 3.2) +
      scale_color_paper(palette) +
      scale_shape_paper(shapes) +
      scale_linetype_paper(linetypes)
  } else {
    p <- p + geom_line(linewidth = 0.95, color = palette[1]) +
      geom_point(size = 3.2, color = palette[1], shape = shapes[1])
  }

  if (!is.null(vline) && !is.null(vline_label)) {
    p <- p + annotate("text", x = vline, y = Inf, label = paste0("  ", vline_label),
                      hjust = 0, vjust = 1.6, size = 4.0, color = "#111111")
  }

  if (y_pct) {
    p <- p + scale_y_continuous(labels = percent_format(accuracy = 1), limits = y_limits)
  } else if (!is.null(y_limits)) {
    p <- p + scale_y_continuous(limits = y_limits)
  }

  p + labs(x = xlab, y = ylab, title = title) +
    theme_paper(
      grid = "y", axes = axes,
      title = !is.null(title),
      legend_pos = if (has_group) legend_pos else "none"
    )
}

#' Clean 2D scatter with dual shape+color encoding, optional fit/45-deg line,
#' and direct ggrepel labels (Crosssell goodness_of_fit style).
plot_scatter_fit <- function(data, x, y, group = NULL, label = NULL,
                             xlab = "", ylab = "", title = NULL,
                             palette = PAL_PAIR, shapes = SHAPES_SOLID,
                             add_45 = FALSE, add_ols = FALSE,
                             log_x = FALSE, log_y = FALSE,
                             y_pct = FALSE, x_dollar_k = FALSE,
                             point_size = 3.5, legend_pos = "bottom") {
  has_group <- !is.null(substitute(group))
  has_label <- !is.null(substitute(label))

  if (has_group) {
    p <- ggplot(data, aes(x = {{ x }}, y = {{ y }}, color = {{ group }}, shape = {{ group }}))
  } else {
    p <- ggplot(data, aes(x = {{ x }}, y = {{ y }}))
  }

  if (add_45) {
    p <- p + geom_abline(slope = 1, intercept = 0, linetype = "dashed", color = PAL_REF, linewidth = 0.7)
  }
  if (add_ols) {
    p <- p + geom_smooth(
      aes(x = {{ x }}, y = {{ y }}), method = "lm", formula = y ~ x, se = FALSE,
      color = PAL_REF, linetype = "dashed", linewidth = 0.85, inherit.aes = FALSE
    )
  }

  if (has_group) {
    p <- p + geom_point(size = point_size, alpha = 0.90) +
      scale_color_paper(palette) +
      scale_shape_paper(shapes)
  } else {
    p <- p + geom_point(size = point_size, alpha = 0.85, color = palette[1], shape = shapes[1])
  }

  if (has_label && requireNamespace("ggrepel", quietly = TRUE)) {
    if (has_group) {
      p <- p + ggrepel::geom_text_repel(
        aes(label = {{ label }}), size = 3.5, show.legend = FALSE,
        box.padding = 0.35, point.padding = 0.25, max.overlaps = 20, seed = 42
      )
    } else {
      p <- p + ggrepel::geom_text_repel(
        aes(label = {{ label }}), size = 3.5, color = PAL_INK,
        box.padding = 0.35, point.padding = 0.25, max.overlaps = 20, seed = 42
      )
    }
  }

  if (log_x) {
    p <- p + scale_x_log10(
      labels = if (x_dollar_k) dollar_format(scale = 1e-3, suffix = "k") else comma_format()
    )
  } else if (x_dollar_k) {
    p <- p + scale_x_continuous(labels = dollar_format(scale = 1e-3, suffix = "k"))
  }

  if (log_y) {
    p <- p + scale_y_log10(labels = comma_format())
  } else if (y_pct) {
    p <- p + scale_y_continuous(labels = percent_format(accuracy = 1))
  }

  p + labs(x = xlab, y = ylab, title = title) +
    theme_paper(
      grid = "both",
      title = !is.null(title),
      legend_pos = if (has_group) legend_pos else "none"
    )
}

#' Horizontal 100% additive decomposition bar chart
#' (Crosssell profit_decomposition style).
plot_stacked_share <- function(data, category, share, component,
                               xlab = "Share (%)", title = NULL,
                               palette = PAL_STACK, bar_width = 0.56,
                               label_min_pct = 8, legend_pos = "bottom") {
  p <- ggplot(data, aes(x = {{ category }}, y = {{ share }}, fill = {{ component }})) +
    geom_col(width = bar_width, color = "white", linewidth = 0.4,
             position = position_stack(reverse = TRUE)) +
    geom_text(
      aes(label = ifelse({{ share }} * 100 >= label_min_pct,
                         sprintf("%.0f%%", {{ share }} * 100), "")),
      position = position_stack(vjust = 0.5, reverse = TRUE),
      color = "white", size = 3.6, fontface = "plain"
    ) +
    coord_flip() +
    scale_fill_paper(palette) +
    scale_y_continuous(labels = percent_format(accuracy = 1), limits = c(0, 1.02),
                       expand = expansion(mult = c(0, 0.02))) +
    labs(x = NULL, y = xlab, title = title) +
    theme_paper(grid = "x", title = !is.null(title), legend_pos = legend_pos) +
    theme(plot.title.position = "plot") +
    guides(fill = guide_legend(nrow = 1))
  p
}

#' Ranked horizontal bar chart in muted neutral gray (PNC yelp_verticality_bar style).
plot_ranked_bars <- function(data, category, value, xlab = "", title = NULL,
                             fill = PAL_BAR, value_pct = FALSE) {
  p <- ggplot(data, aes(x = reorder({{ category }}, {{ value }}), y = {{ value }})) +
    geom_col(fill = fill, width = 0.72) +
    coord_flip() +
    scale_y_continuous(
      labels = if (value_pct) percent_format(accuracy = 1) else comma_format(),
      expand = expansion(mult = c(0, 0.06))
    ) +
    labs(x = NULL, y = xlab, title = title) +
    theme_paper(grid = "both", title = !is.null(title), legend_pos = "none")
  p
}

# --- Validated Exporter (Enforces Single-Panel Rule) --------------------------

save_paper_fig <- function(plot, path_stem, width = 7.5, height = 5.0,
                           formats = c("pdf", "png"), dpi = 300,
                           allow_facets = FALSE, strip_pdf_title = TRUE) {
  if (!allow_facets && !inherits(plot$facet, "FacetNull")) {
    stop(
      "Multi-panel faceted plot blocked by chart grammar (single-panel rule). ",
      "Export separate single-panel files instead, or pass allow_facets = TRUE explicitly."
    )
  }

  out_dir <- dirname(path_stem)
  if (!dir.exists(out_dir)) dir.create(out_dir, recursive = TRUE)

  pdf_dev <- if (capabilities("cairo")) cairo_pdf else "pdf"
  written <- character()

  if ("pdf" %in% formats) {
    f_pdf <- paste0(path_stem, ".pdf")
    p_pdf <- if (isTRUE(strip_pdf_title)) {
      plot + theme(plot.title = element_blank())
    } else {
      plot
    }
    ggsave(f_pdf, plot = p_pdf, width = width, height = height, device = pdf_dev, bg = "white")
    written <- c(written, f_pdf)
  }
  if ("png" %in% formats) {
    f_png <- paste0(path_stem, ".png")
    ggsave(f_png, plot = plot, width = width, height = height, dpi = dpi, bg = "white")
    written <- c(written, f_png)
  }
  invisible(written)
}
