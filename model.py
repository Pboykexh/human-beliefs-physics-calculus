"""A dynamical-systems model of belief, meaning, and lived trajectory.

This module formalises an *analogy*: a belief is treated like a particle
moving in a potential landscape.  The mathematics (calculus, damped
oscillation, gradient flow, coupled oscillators) is real; the mapping
from those equations to a human mind is a modelling choice, not a proof
about consciousness, the soul, God, or the meaning of existence.

State variables for one person
------------------------------
x(t) : belief position.  By convention x = -1 and x = +1 are two settled
       positions on one question (for example "this is false" / "this is
       true").  x near 0 is uncertainty or transition.
v(t) : dx/dt, the rate at which the belief is changing ("conviction
       momentum" in the analogy).
M(t) : meaning/coherence, an operational proxy in [0, 1] for how aligned
       belief, action, and lived experience feel at time t.

Equations
---------
    V(x)  = a (x^2 - 1)^2 - h x                (double-well potential)
    dx/dt = v
    dv/dt = -gamma v - V'(x) + E(t) + u(t) + social(t)
    dM/dt = alpha * coherence(x, action(t)) - beta * M

where E(t) is evidence/life events, u(t) is deliberate agency (bounded
effort), gamma is damping (openness, forgetting, emotional settling),
a sets the barrier between settled positions, and h tilts the landscape
toward one side (upbringing, prior experience, temperament).

"Existence" is treated, again by explicit definition rather than by
discovery, as a *trajectory* through state space over a lifetime, and
summarised by integrals such as the meaning-weighted lived time
``integral M(t) dt``.  See docs/philosophy.md for what this can and
cannot claim.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Iterable, Sequence

import numpy as np

TimeFunction = Callable[[float], float]

# np.trapezoid is NumPy >= 2.0; np.trapz is the older spelling.
_trapz = getattr(np, 'trapezoid', None) or np.trapz


# ---------------------------------------------------------------------------
# Potential landscape
# ---------------------------------------------------------------------------

def potential(x, a: float = 1.0, h: float = 0.0):
    """Double-well potential V(x) = a (x^2 - 1)^2 - h x.

    The two wells are settled belief positions; the hill between them is
    the cost of changing one's mind (dissonance, social cost, habit).
    ``h`` tilts the landscape so one position is easier to settle into.
    """
    x = np.asarray(x, dtype=float)
    return a * (x**2 - 1.0) ** 2 - h * x


def potential_derivative(x, a: float = 1.0, h: float = 0.0):
    """V'(x) = 4a x (x^2 - 1) - h.  The restoring force is -V'(x)."""
    x = np.asarray(x, dtype=float)
    return 4.0 * a * x * (x**2 - 1.0) - h


def equilibria(a: float = 1.0, h: float = 0.0) -> np.ndarray:
    """Real roots of V'(x) = 0, sorted.

    With no tilt these are x = -1, 0, +1: two stable equilibria (the
    wells) and one unstable equilibrium (the barrier top).  A strong
    enough tilt destroys one well entirely (a saddle-node bifurcation),
    which is the model's picture of a position becoming untenable.
    """
    if a <= 0:
        raise ValueError("a must be positive")
    roots = np.roots([4.0 * a, 0.0, -4.0 * a, -h])
    real = sorted(r.real for r in roots if abs(r.imag) < 1e-8)
    return np.array(real, dtype=float)


def barrier_height(a: float = 1.0) -> float:
    """Height of the barrier above either well when h = 0: V(0) - V(1) = a."""
    return float(potential(0.0, a=a) - potential(1.0, a=a))


def mechanical_energy(x, v, a: float = 1.0, h: float = 0.0):
    """E = v^2 / 2 + V(x).  With damping and no forcing, dE/dt = -gamma v^2 <= 0."""
    return 0.5 * np.asarray(v, dtype=float) ** 2 + potential(x, a=a, h=h)


# ---------------------------------------------------------------------------
# Evidence / forcing helpers
# ---------------------------------------------------------------------------

def constant(value: float) -> TimeFunction:
    return lambda t: float(value)


def gaussian_pulse(amplitude: float, centre: float, width: float) -> TimeFunction:
    """A life event / piece of evidence concentrated around ``centre``."""
    if width <= 0:
        raise ValueError("width must be positive")
    return lambda t: float(amplitude * np.exp(-0.5 * ((t - centre) / width) ** 2))


def combine(*functions: TimeFunction) -> TimeFunction:
    return lambda t: float(sum(f(t) for f in functions))


def step(amplitude: float, start: float) -> TimeFunction:
    """Evidence that arrives at ``start`` and stays (a new environment)."""
    return lambda t: float(amplitude if t >= start else 0.0)


# ---------------------------------------------------------------------------
# Single-person simulation (classical RK4)
# ---------------------------------------------------------------------------

@dataclass
class BeliefParams:
    a: float = 1.0          # barrier / depth of settled positions
    h: float = 0.0          # prior tilt toward +1
    gamma: float = 0.35     # damping: settling, openness, forgetting
    alpha: float = 0.18     # rate meaning is built by coherence
    beta: float = 0.25      # rate meaning decays without renewal
    coherence_width: float = 0.7

    def __post_init__(self) -> None:
        if self.a <= 0 or self.gamma < 0 or self.alpha < 0 or self.beta < 0:
            raise ValueError("a > 0 and gamma, alpha, beta >= 0 are required")
        if self.coherence_width <= 0:
            raise ValueError("coherence_width must be positive")


@dataclass
class Trajectory:
    t: np.ndarray
    x: np.ndarray
    v: np.ndarray
    meaning: np.ndarray
    params: BeliefParams = field(default_factory=BeliefParams)

    @property
    def final_belief(self) -> float:
        return float(self.x[-1])

    @property
    def transitions(self) -> int:
        """Number of times the belief crossed x = 0 (changed sides)."""
        signs = np.sign(self.x)
        signs = signs[signs != 0]
        return int(np.sum(signs[1:] != signs[:-1])) if len(signs) > 1 else 0

    @property
    def residence_fraction_positive(self) -> float:
        """Fraction of sampled time spent on the x > 0 side."""
        return float(np.mean(self.x > 0))

    def existence_integral(self) -> float:
        """Meaning-weighted lived time: integral of M(t) dt (trapezoid)."""
        return float(_trapz(self.meaning, self.t))

    def trajectory_length(self) -> float:
        """Arc length travelled in (x, M) state space: integral |d(state)|.

        A life that changes and grows traces a longer path than one that
        stays at a fixed point, whatever the endpoints are.
        """
        dx = np.diff(self.x)
        dm = np.diff(self.meaning)
        return float(np.sum(np.hypot(dx, dm)))

    def agency_cost(self, u: TimeFunction) -> float:
        """Effort integral of u(t)^2 dt for a deliberate-control input."""
        values = np.array([u(float(ti)) for ti in self.t])
        return float(_trapz(values**2, self.t))

    def summary(self) -> dict:
        return {
            "final_belief": self.final_belief,
            "transitions": self.transitions,
            "residence_fraction_positive": self.residence_fraction_positive,
            "mean_meaning": float(np.mean(self.meaning)),
            "peak_meaning": float(np.max(self.meaning)),
            "existence_integral": self.existence_integral(),
            "trajectory_length": self.trajectory_length(),
        }


def coherence(x: float, action: float, width: float = 0.7) -> float:
    """Alignment between belief x and lived action, in (0, 1].

    Acting against what you believe (or believing against how you must
    live) lowers coherence; acting in line with belief raises it.
    """
    return float(np.exp(-0.5 * ((x - action) / width) ** 2))


def _derivatives(state, t, params: BeliefParams, evidence, agency, action, social):
    x, v, m = state
    force = (
        -params.gamma * v
        - float(potential_derivative(x, a=params.a, h=params.h))
        + evidence(t)
        + agency(t)
        + social(t, x)
    )
    dm = params.alpha * coherence(x, action(t), params.coherence_width) - params.beta * m
    return np.array([v, force, dm], dtype=float)


def simulate_single(
    t_end: float = 40.0,
    dt: float = 0.02,
    x0: float = -1.0,
    v0: float = 0.0,
    meaning0: float = 0.2,
    params: BeliefParams | None = None,
    evidence: TimeFunction | None = None,
    agency: TimeFunction | None = None,
    action: TimeFunction | None = None,
    social: Callable[[float, float], float] | None = None,
    noise: float = 0.0,
    seed: int | None = None,
) -> Trajectory:
    """Integrate one person's belief/meaning trajectory with RK4.

    ``action(t)`` is how the person actually lives; it defaults to
    following their belief (action = x), i.e. perfect coherence.
    ``noise`` adds seeded Gaussian kicks to dv (unmodelled life events),
    applied after each deterministic RK4 step (Euler-Maruyama style).
    """
    params = params or BeliefParams()
    evidence = evidence or constant(0.0)
    agency = agency or constant(0.0)
    follows_belief = action is None
    action = action or (lambda t: 0.0)
    social = social or (lambda t, x: 0.0)
    if dt <= 0 or t_end <= 0:
        raise ValueError("dt and t_end must be positive")

    n = int(round(t_end / dt)) + 1
    t = np.linspace(0.0, dt * (n - 1), n)
    states = np.empty((n, 3), dtype=float)
    states[0] = [x0, v0, meaning0]
    rng = np.random.default_rng(seed)

    for i in range(n - 1):
        ti, yi = t[i], states[i]
        act = (lambda tt, _x=yi[0]: _x) if follows_belief else action
        k1 = _derivatives(yi, ti, params, evidence, agency, act, social)
        k2 = _derivatives(yi + 0.5 * dt * k1, ti + 0.5 * dt, params, evidence, agency, act, social)
        k3 = _derivatives(yi + 0.5 * dt * k2, ti + 0.5 * dt, params, evidence, agency, act, social)
        k4 = _derivatives(yi + dt * k3, ti + dt, params, evidence, agency, act, social)
        states[i + 1] = yi + (dt / 6.0) * (k1 + 2 * k2 + 2 * k3 + k4)
        if noise > 0:
            states[i + 1, 1] += noise * np.sqrt(dt) * rng.standard_normal()
        # Meaning is defined on [0, 1]; keep the proxy in range.
        states[i + 1, 2] = np.clip(states[i + 1, 2], 0.0, 1.0)

    return Trajectory(t=t, x=states[:, 0], v=states[:, 1], meaning=states[:, 2], params=params)


# ---------------------------------------------------------------------------
# Bayesian-flavoured view: log-odds
# ---------------------------------------------------------------------------

def belief_from_log_odds(log_odds):
    """Map log-odds L to a position x = tanh(L / 2) in (-1, 1).

    This is the same map that turns a probability p into x = 2p - 1, so
    the oscillator picture and a Bayesian updating picture can be
    compared on one axis.  It does not make either picture true.
    """
    return np.tanh(np.asarray(log_odds, dtype=float) / 2.0)


def log_odds_from_belief(x):
    x = np.clip(np.asarray(x, dtype=float), -0.999999, 0.999999)
    return 2.0 * np.arctanh(x)
