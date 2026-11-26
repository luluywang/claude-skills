# Auctions

## Model and estimators

- **First-price, independent private values** (Guerre, Perrigne, and Vuong 2000): invert
  each bid to a value, v = b + G(b) / ((n − 1) g(b)), using the empirical bid distribution
  and density, then estimate the value distribution. Trim near the boundaries where kernel
  density estimates are biased.
- **Ascending / second-price** (Haile and Tamer 2003): bids bound values; use bounds rather
  than point identification when bidders may not bid their values.
- **Unobserved auction heterogeneity**: deconvolution (Krasnokutskaya 2011) or homogenize bids
  on observables first (Haile, Hong, and Shum 2003).
- **Entry**: endogenous participation (Levin and Smith 1994; Samuelson 1985) changes
  counterfactual revenue and reserve prices.

## Grounding fact and raw-data figure

The raw bid distribution, and mean bids against the number of bidders. Under private values, bids rise with competition in first-price auctions; the raw pattern is the first test of the value model.

## Identification

Private values with symmetric bidders and the number of bidders exogenous: the value
distribution is identified from the bid distribution. Affiliated or common values: not
identified from bids alone without more structure. Test for common values by how bids
change with the number of bidders.

## Required diagnostics (keys)

| Key | Test | Fails when |
|---|---|---|
| `simulate_recover` | Simulate values, compute equilibrium bids, recover the value distribution. | Recovered quantiles outside bands |
| `monotone_inverse` | Pseudo-values increase with bids. | Non-monotone (model rejection or bandwidth too small) |
| `bandwidth_sensitivity` | Value quantiles across bandwidths. | Large changes |
| `n_bidders_exogeneity` | Bids vs. number of bidders conditional on observables. | Patterns inconsistent with private values |

## Counterfactuals

Optimal reserve price, format change, number of bidders. Re-solve equilibrium bids; with
entry, re-solve the entry equilibrium (see `counterfactuals.md`).
