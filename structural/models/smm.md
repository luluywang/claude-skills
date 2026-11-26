# Simulated method of moments and GMM for general models

Use when the model has no tractable likelihood: life-cycle consumption and savings, search
models, firm dynamics, heterogeneous-agent models.

## Estimator

θ̂ = argmin (m̂_data − m_sim(θ))' W (m̂_data − m_sim(θ)), with simulated moments from S
simulated datasets using common random numbers (fixed draws across θ). Optimal W is the
inverse of the moment covariance; diagonal W is more robust in small samples. SEs:
(1 + 1/S) (G'WG)⁻¹ G'WΩWG (G'WG)⁻¹.

Optimizers: start with a global method (Nelder-Mead from many starts, or differential
evolution, or Sobol grid search), then a local gradient method. The simulated objective is
not smooth when simulated choices are discrete; smooth them (logit kernel) or use
derivative-free methods.

## Grounding fact and raw-data figure

Each targeted moment, plotted from raw data before estimation (life-cycle profiles, transition rates, distributions). The moments a parameter mainly responds to are the fact behind that parameter.

## Identification

Choose moments that each respond to a different parameter. Before estimation, compute the
Jacobian G = ∂m_sim/∂θ at a plausible θ: a column near zero means that parameter does not
move any moment (not identified by these moments); two nearly collinear columns mean the
moments cannot separate those parameters. Report the singular values of G scaled by moment
SEs.

## Required diagnostics (keys)

| Key | Test | Fails when |
|---|---|---|
| `simulate_recover` | Simulate data at θ₀ with the real sample size, compute the data moments, re-estimate. | Outside 2 SEs, or depends on the start |
| `jacobian_rank` | Singular values of the scaled G at the estimate. | Smallest singular value near zero → `weak_identification` or `not_identified` |
| `moment_sensitivity` | Andrews, Gentzkow, and Shapiro (2017) Λ. | — (report; names which moments drive each parameter) |
| `multistart` | ≥ 10 starts from a space-filling design. | Different optima |
| `draw_stability` | Estimates with S and 2S simulations, different seeds. | Estimates move by more than about half an SE |
| `fit_targeted` | Each targeted moment: data, model, t-stat of the difference. | Large misses on moments that identify key parameters |
| `fit_untargeted` | At least two moments not used in estimation. | Large misses |
| `overid_test` | J-test with optimal W, when over-identified. | Rejects (report; models are approximations, but say which moments fail) |

## Traps

- **Moment chosen because it fits** → pre-specify the moments in `PLAN.md`.
- **Chatter** in the objective from new random draws at each θ → fix the draws.
- **Parameters at bounds** → non-standard inference; say so.
- **Scale**: rescale parameters so they are of similar magnitude in estimation space.
