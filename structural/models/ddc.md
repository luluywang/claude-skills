# Dynamic discrete choice

## Model

Agent chooses a_t ∈ {0, ..., J} each period to maximize E Σ β^t [u(x_t, a_t; θ) + ε_t(a_t)],
with observed state x_t following a Markov transition f(x' | x, a) and ε i.i.d. type-I
extreme value (conditional independence; Rust 1987). Choice-specific values solve a
fixed point: v(x, a) = u(x, a) + β E[ln Σ_a' exp v(x', a') | x, a] + Euler constant.

## Estimators

- **NFXP** (Rust 1987): outer loop over θ, inner loop solves the Bellman fixed point (value
  iteration, then Newton-Kantorovich near convergence). Exact, slow for large state spaces.
- **Two-step CCP** (Hotz and Miller 1993): estimate choice probabilities nonparametrically,
  invert to values, estimate θ. Fast, finite-sample bias.
- **NPL** (Aguirregabiria and Mira 2002): iterate CCP to the NFXP solution.
- **MPEC** (Su and Judd 2012): solve as constrained optimization.
- Transitions f are estimated in a first step from observed state changes. Account for this
  first step in SEs (bootstrap the two steps, or the full-information likelihood).
- Unobserved types: finite mixture with EM (Arcidiacono and Miller 2011).

## Grounding fact and raw-data figure

Empirical choice frequencies by state (for engine replacement: the raw replacement hazard by mileage bin, with counts). The slope of this hazard is the fact the flow-cost and replacement-cost parameters must reproduce.

## Identification

- **Flow utilities** are identified only relative to a normalization (one action's utility
  set to zero in some state) and given β and the distribution of ε (Magnac and Thesmar
  2002).
- **The discount factor β is generally not identified** from choice data alone without an
  exclusion restriction: a variable that affects future payoffs but not current utility
  (Abbring and Daljord 2020). With functional form alone, the likelihood in β is usually
  nearly flat. Fix β (state the value and why) or find the exclusion restriction. If asked
  to estimate β, estimate it, report a profile-likelihood CI, and flag
  `weak_identification`.
- **Replacement/exit costs** are identified by how choice probabilities change with the
  state; **flow cost slopes** by how hazard rates rise with the state.

## Naive comparison

The static model (β = 0) estimated by logit on the same data. Report as `naive`; the gap
shows what forward-looking behavior changes.

## Required diagnostics (keys)

| Key | Test | Fails when |
|---|---|---|
| `simulate_recover` | Simulate panels at chosen θ; recover θ from multiple starts. | Outside 2 SEs, or flat profile |
| `gradient_norm` | Gradient of the log-likelihood at the optimum (in estimation space). | Norm above about 1e-4 relative to the scale of the log-likelihood |
| `hessian_pd` | Smallest eigenvalue of the negative Hessian; condition number. | Not positive definite, or condition number above about 1e8 |
| `multistart` | Estimates from ≥ 5 starts. | Different optima with different implications |
| `inner_loop_tolerance` | Bellman fixed point tolerance 1e-12 or tighter in NFXP; report iterations. | Looser tolerance or unconverged inner loop |
| `fit_ccp` | Model choice probabilities by state vs. empirical frequencies (figure). | Systematic misfit in states with many observations |
| `profile_likelihood` | Profile log-likelihood in each weakly identified parameter (β always if estimated); 95% CI = parameter values within 1.92 of the maximum. | Profile flat over economically different values |

## Traps

- **Treating β as estimated** when the likelihood is flat → the Hessian SE is meaningless and
  tiny or huge by accident. Profile likelihood is the honest CI.
- **Coarse state discretization** → biased costs; test a finer grid.
- **Unobserved heterogeneity** → persistent unobserved types bias the state-dependence
  parameters; test a 2-type mixture.
- **Non-stationary environment** treated as stationary.

## Counterfactuals

Change costs, subsidies, or the transition process; re-solve the value function and simulate
choices. Single-agent: no equilibrium, but report uncertainty from θ. Dynamic games: see
`entry.md` and `counterfactuals.md` for multiplicity.
