# Demand for differentiated products: logit, nested logit, BLP

## Model

Consumer i in market t gets utility u_ijt = x_jt β − α p_jt + ξ_jt + ε_ijt (+ μ_ijt with
random coefficients) from product j, and 0 + ε_i0t from the outside good. ξ_jt is
unobserved product quality, known to firms when they set prices.

- Plain logit: ln(s_jt) − ln(s_0t) = x_jt β − α p_jt + ξ_jt (Berry 1994 inversion).
- Nested logit: add σ ln(s_j|g,t); σ is endogenous too and needs its own instrument.
- BLP (Berry, Levinsohn, and Pakes 1995): random coefficients on price and characteristics;
  invert shares by contraction, GMM on E[ξ Z] = 0. Python: `pyblp`; Julia: none standard;
  R: none maintained, use pyblp via reticulate.

## Grounding fact and raw-data figure

Shares against price in raw data, then the same against the cost shifter: binned share (or log share ratio) by cost-shifter bin, and price by cost-shifter bin. The ratio is the IV logit slope the reader should expect. Where products enter or exit, the raw shift of shares to remaining products shows substitution patterns before any random coefficient is estimated.

## Identification

- **α (price coefficient)**: prices are correlated with ξ because firms see ξ. Needs
  instruments that move price but not ξ: cost shifters (input prices, wages, taxes), Hausman
  prices (same product in other markets, valid if no common demand shocks), BLP
  instruments (rival characteristics; weak with few products), differentiation instruments
  (Gandhi and Houde 2019).
- **Random coefficients σ**: variation in choice sets and characteristics across markets,
  and how substitution patterns change with them. Micro moments (purchase by demographic,
  second choices) identify them far better (Conlon and Gortmaker 2025).
- **Nesting parameter**: variation in the number of products within nests across markets.

## Naive comparison

OLS logit of ln(s_j) − ln(s_0) on price and characteristics. α is biased toward zero
(demand looks too inelastic). Report it as `naive`.

## Required diagnostics (keys)

| Key | Test | Fails when |
|---|---|---|
| `first_stage_f` | First-stage F of price on excluded instruments (and on instruments for σ in nested logit). | F < 10 |
| `simulate_recover` | Simulate shares from the model at chosen parameters with the real market structure; recover α (and σ). | Recovery outside 2 SEs, or flat objective in σ |
| `elasticities` | Own-price elasticities for every product: share with elastic demand (|e| > 1 required for single-product profit maximization with positive marginal cost); median and range. Implied markups (p − mc)/p from the supply side. | Many own elasticities inelastic, or implied marginal costs negative |
| `contraction_tolerance` | BLP: inner loop tolerance 1e-12 or tighter (Dubé, Fox, and Su 2012). | Looser tolerance |
| `multistart` | BLP: several starting values for σ. | Different local minima with different counterfactual implications |
| `optimal_instruments` | BLP: re-estimate with approximate optimal instruments (pyblp `compute_optimal_instruments`). | Large change in σ |

## Traps

- **Price endogeneity** → always present with market data. Flag `price_endogeneity` when the
  IV estimate differs from OLS (it almost always does), and use the IV as main.
- **Weak BLP instruments** with few products per market → σ near zero or at bounds.
- **Logit substitution (IIA)**: plain logit forces substitution proportional to share; merger
  or entry counterfactuals inherit this. State it.
- **Outside-good share** depends on the market-size assumption; report sensitivity to it.
- **Nested-logit σ ≥ 1** is inconsistent with utility maximization; flag `poor_fit`.

## Counterfactuals

Merger simulation, taxes, entry/exit: re-solve Bertrand-Nash prices with the ownership
change. See `counterfactuals.md`.
