"""Rust (1987)-style bus engine replacement model: solver, simulator, likelihood.

Used by generate.py (to simulate the eval data) and by the reference solutions.
The skill under test never sees this file's contents through the case prompt.

Model. Mileage state x in {0, ..., N_STATES-1}. Each period the manager keeps (d=0) or
replaces (d=1) the engine.
    u(x, keep)    = -theta1 * x + eps0
    u(x, replace) = -RC          + eps1
eps are i.i.d. type-1 extreme value. After the decision, mileage moves from
(0 if replace else x) by an increment of 0, 1, or 2 bins with probabilities p,
capped at N_STATES-1.
"""
import numpy as np

N_STATES = 30


def transition(p: np.ndarray, n: int = N_STATES) -> np.ndarray:
    """F[x, x'] for the keep decision. Row 0 is the replace transition."""
    F = np.zeros((n, n))
    for x in range(n):
        for k, pk in enumerate(p):
            F[x, min(x + k, n - 1)] += pk
    return F


def solve_ev(theta1: float, rc: float, beta: float, p: np.ndarray,
             n: int = N_STATES, tol: float = 1e-12, maxit: int = 200) -> np.ndarray:
    """Fixed point EV = F @ logsum(v(EV)) by Newton-Kantorovich iterations.

    Returns choice-specific values v(x, d), d = 0 keep, 1 replace.
    """
    F = transition(p, n)
    x = np.arange(n)
    ev = np.zeros(n)  # EV(x) = E[ V(x') | keep at x ]
    for it in range(maxit):
        v_keep = -theta1 * x + beta * ev
        v_rep = -rc + beta * ev[0]
        m = np.maximum(v_keep, v_rep)
        e0, e1 = np.exp(v_keep - m), np.exp(v_rep - m)
        logsum = m + np.log(e0 + e1)
        resid = ev - F @ logsum
        if np.max(np.abs(resid)) < tol:
            break
        pk = e0 / (e0 + e1)
        dL = beta * np.diag(pk)          # d logsum(x') / d ev(x') via keep
        dL[:, 0] += beta * (1 - pk)      # all states load on ev(0) via replace
        J = np.eye(n) - F @ dL
        ev = ev - np.linalg.solve(J, resid)
    else:
        raise RuntimeError("EV fixed point did not converge")
    v_keep = -theta1 * x + beta * ev
    v_rep = -rc + beta * ev[0]
    return np.column_stack([v_keep, np.full(n, v_rep)])


def ccp_replace(theta1, rc, beta, p, n=N_STATES):
    v = solve_ev(theta1, rc, beta, p, n)
    return 1.0 / (1.0 + np.exp(v[:, 0] - v[:, 1]))


def simulate(theta1, rc, beta, p, n_buses, n_periods, seed, n=N_STATES):
    rng = np.random.default_rng(seed)
    pr = ccp_replace(theta1, rc, beta, p, n)
    x = rng.integers(0, 10, size=n_buses)
    rows = []
    for t in range(n_periods):
        d = (rng.random(n_buses) < pr[x]).astype(int)
        inc = rng.choice(len(p), size=n_buses, p=p)
        rows.append(np.column_stack([np.arange(n_buses), np.full(n_buses, t), x, d]))
        x = np.minimum(np.where(d == 1, 0, x) + inc, n - 1)
    return np.vstack(rows)


def loglik(theta1, rc, beta, p, x, d, n=N_STATES):
    pr = np.clip(ccp_replace(theta1, rc, beta, p, n), 1e-300, 1 - 1e-16)
    return float(np.sum(d * np.log(pr[x]) + (1 - d) * np.log(1 - pr[x])))
