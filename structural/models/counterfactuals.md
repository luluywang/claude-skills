# Counterfactuals and equilibrium checks

A counterfactual is only as good as the solve behind it. Every counterfactual result in
the memo carries an equilibrium status and an interval.

## Solve

0. Replicate the baseline first. Re-solve the model under the status-quo policy (for a
   merger: pre-merger ownership, recovered costs, estimated demand) from a start away from
   the data, and check that it returns the observed equilibrium (prices, shares) within
   tolerance. Report the largest gap as diagnostic `baseline_replication`. If it fails, the
   cost recovery or the solver is wrong; fix that before any counterfactual.
1. Start from the observed equilibrium (the data) as the first starting point. Then use at
   least 4 more starts spread over the feasible region.
2. Use a solver suited to the system: Newton-type on the first-order conditions for pricing
   games (with the ζ-markup formulation of Morrow and Skerlos 2011 for Bertrand-Nash with
   logit-family demand); damped best-response iteration as a check; homotopy (move the
   policy from the status quo to the counterfactual in small steps, warm-starting each
   step) when the direct solve fails.
3. Hold simulation draws fixed between the baseline and the counterfactual.

## Classify every solution

Record one status per solve (diagnostic `equilibrium_status`):

| Status | Check |
|---|---|
| Interior equilibrium | max |FOC| below tolerance, all players strictly inside bounds, each player's second-order condition holds (own profit concave at the solution) |
| Corner equilibrium | some players at a bound; the KKT conditions hold: interior players' FOCs below tolerance, bound players' FOCs signed into the bound. A player whose profit keeps rising toward a bound is at a corner. This is an equilibrium, not a solver failure. |
| Oscillating | iterates repeat with no downward trend in the residual |
| Stalled | residual stops falling while steps shrink |
| Diverged | iterates or residual grow without bound |
| Multiple | two or more distinct solutions pass the interior or corner check from different starts → flag `multiple_equilibria` |
| Draw-sensitive | the status changes when simulation draws double |

Before calling a failed solve a solver bug, check the corner condition. Before calling it
a model failure, check that every input to the solve (estimates, draws, cost recovery) comes
from the same specification and the same run.

## Report

- The counterfactual change in the outcomes of interest (prices, quantities, welfare by
  group, profits), with a CI from re-solving at parameter draws (bootstrap replicates or
  draws from the estimated asymptotic distribution). Report how many draws failed to solve
  and their status, rather than dropping them silently.
- Sensitivity to the least-trusted parameter: re-solve across its CI.
- Welfare: state the measure (compensating variation, consumer surplus in money using the
  price coefficient) and its assumptions (no income effects with quasi-linear utility).
- Diagnostic keys: `baseline_replication`, `equilibrium_status`, `multistart_cf`, `draw_stability_cf`,
  `parameter_uncertainty_cf`.
