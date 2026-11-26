# Entry and static discrete games

## Model and estimators

- **Entry thresholds** (Bresnahan and Reiss 1991): ordered probit of the number of firms on
  market size; the ratio of thresholds per firm measures how competition changes with entry.
- **Heterogeneous firms, complete information** (Berry 1992; Ciliberto and Tamer 2009):
  multiple equilibria give bounds (moment inequalities) unless an equilibrium selection rule
  is assumed.
- **Incomplete information games** (Seim 2006; Bajari, Hong, Krainer, and Nekipelov 2010):
  two-step: estimate beliefs (entry probabilities) then payoffs.
- **Dynamic games** (Bajari, Benkard, and Levin 2007; Pakes, Ostrovsky, and Berry 2007;
  Aguirregabiria and Mira 2007): CCP-based; inherit multiplicity issues.

## Grounding fact and raw-data figure

Number of firms against market size (population), raw, with counts per cell (Bresnahan and Reiss 1991). How much market size it takes to support each extra firm is the fact the competition parameters must reproduce.

## Identification

Market-level shifters of profit that vary independently across firms (distance to a firm's
own headquarters, firm-specific cost shifters) identify competitive effects separately
from common market unobservables. Without them, a positive correlation in unobserved
profitability masks competition.

## Required diagnostics (keys)

| Key | Test | Fails when |
|---|---|---|
| `simulate_recover` | Simulate markets from the game with a stated selection rule; recover payoffs. | Outside 2 SEs |
| `multiple_equilibria_check` | Count equilibria at the estimates for a sample of markets. | Many markets with multiple equilibria while estimation assumed uniqueness → flag `multiple_equilibria` |
| `unobserved_heterogeneity` | Estimates with and without a market random effect. | Competition effect changes sign |
| `fit_market_structure` | Predicted vs. actual distribution of the number of firms. | Misfit |

## Traps

- **Assuming a unique equilibrium** when the game has several.
- **Market definition**: overlapping markets bias competition effects.
- **Bounds reported as points**: with moment inequalities, report the identified set.
