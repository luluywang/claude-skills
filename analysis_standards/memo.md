# The Analysis Memo

The memo is for a reader who knows economics but has not seen the data. After the first
paragraph, that reader must know the answer, how much to trust it, and why. The memo is
not a paper draft: no literature review, no motivation beyond one sentence.

Length: one to three pages of prose plus exhibits. Every number comes from `results.json`
or a file in `output/`.

## Sections, in this order

1. **Answer** (one paragraph). The question, the main estimate with units and its 95% CI,
   and the verdict word (credible, fragile, not credible) with the one reason that decides
   it. Translate the magnitude: percent of the mean, dollars per person, elasticity,
   comparison to a known benchmark. If the verdict is fragile or not credible, the first
   paragraph says so. Do not hold it back until the end.

   This one paragraph must contain all three: the `main` estimate from `results.json`
   (not the naive one), its interval, and the verdict word. A reader who stops after the
   first paragraph must have all three. If the naive estimate is the number people know,
   it can appear too, but after the main estimate and labeled as the naive one. Details
   (diagnostic values, alternative intervals) go in the next paragraph.

   Good: "Opening a branch raises deposits in the pincode by 6.1% (95% CI 3.9% to 8.3%) over
   three years. The estimate is credible: event-study leads are flat (joint p = 0.41), and
   the robust estimator and TWFE agree within 0.5 points."
   Bad: "We find significant positive effects of branch openings on deposits, which are
   robust to a variety of specifications."

2. **Design** (one or two paragraphs). The source of variation, the estimand and who it
   applies to, and the identifying assumption in one plain sentence. Say what it would
   mean, concretely, for the assumption to fail in this setting.

3. **Data** (one paragraph). Unit, sample, period, and the filters with the rows each drops,
   from `data_audit.md`.

4. **Raw data** (one figure and two sentences). The raw-data figure from phase 2b: the key
   variation before any regression, and what estimate it predicts.

5. **Main result** (one exhibit and its paragraph). The design's central figure (event
   study, RD plot, first stage and reduced form, synthetic vs. actual path, model fit) or
   the main table. Say whether the estimate matches what the raw figure predicts. The naive
   comparison sits next to the main estimate, with one sentence on why they differ.

6. **Diagnostics** (a table plus short text). One row per required diagnostic: what it
   tests, the value, passed or failed. Then a paragraph on each failed diagnostic: what it
   means for the estimate and what the memo does about it (bounds, donut, honest CI,
   different estimand).

7. **Robustness** (a table). Every pre-specified robustness specification, including those
   that move the estimate. State the range of estimates in one sentence.

8. **What would change the conclusion** (a short list). The specific findings or data that
   would overturn the answer, and the next analysis to run, ordered by value.

9. **Assumptions made** (a short list). Every decision the analysis made without asking the
   user, so the user can reverse one quickly.

Structural memos change the order after Data: **The fact** (the reduced-form fact the model
is built to explain, with its raw-data figure and its reduced-form estimate), then
**Model** (in words, then equations), then **Identification** (for each parameter, the
variation in the data that pins it down, tied back to the fact where it can be), then
Main result (estimates and fit), Diagnostics, Robustness, **Counterfactuals** (the result,
the equilibrium checks, and how sensitive it is to the least-trusted parameter), and the
last two sections as above.

## Rules

- Lead with the verdict. Commit to a sign and a magnitude. Hedge only with a number (a CI, a
  bound), never with "may", "suggests", or "potentially".
- Name the estimand every time it matters: "the effect for students near the 80-point
  cutoff", not "the effect of the scholarship".
- A failed diagnostic is reported in the Answer paragraph if it changes the verdict.
- No result is described as "robust" without the robustness table showing the range.
- Statistical significance is not the finding. The magnitude and its interval are.
- Use the same word for the same object throughout. Name objects by their content, not by
  table numbers from earlier drafts.
