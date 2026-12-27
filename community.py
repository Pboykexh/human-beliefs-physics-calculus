"""Communities: coupled belief oscillators and Kuramoto synchronisation.

Two complementary pictures of people influencing each other:

1. Coupled double wells -- each person has their own belief landscape and
   is pulled toward the community mean with strength K.  Weak coupling
   preserves polarisation (two camps in two wells); strong coupling can
   produce consensus, for better or worse.  The model says nothing about
   which consensus, if any, is *true*.

2. Kuramoto oscillators -- each person has a phase theta (think shared
   rhythm: worship, protest, celebration, mourning) and a natural
   frequency.  Above a critical coupling the phases lock and the group
   moves as one, measured by the order parameter R in [0, 1].
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .model import BeliefParams, potential_derivative


@dataclass
class CommunityResult:
    t: np.ndarray
    x: np.ndarray          # shape (n_times, n_agents)
    v: np.ndarray
    coupling: float

    @property
    def mean_belief(self) -> np.ndarray:
        return self.x.mean(axis=1)

    @property
    def polarisation(self) -> np.ndarray:
        """Standard deviation across agents: 0 = consensus, ~1 = two camps."""
        return self.x.std(axis=1)

    def summary(self) -> dict:
        return {
            "coupling": self.coupling,
            "final_mean_belief": float(self.mean_belief[-1]),
            "final_polarisation": float(self.polarisation[-1]),
            "initial_polarisation": float(self.polarisation[0]),
            "fraction_positive_final": float(np.mean(self.x[-1] > 0)),
        }


def simulate_community(
    n_agents: int = 60,
    coupling: float = 0.2,
    t_end: float = 40.0,
    dt: float = 0.02,
    params: BeliefParams | None = None,
    seed: int = 7,
    initial_split: float = 0.5,
    tilt_spread: float = 0.15,
) -> CommunityResult:
    """Coupled double-well agents, integrated with RK4.

    Agents start split between the two wells (``initial_split`` fraction
    near +1).  Each agent has a small personal tilt drawn from a seeded
    normal distribution, so the community is not made of clones.
    """
    if n_agents < 2:
        raise ValueError("need at least 2 agents")
    params = params or BeliefParams()
    rng = np.random.default_rng(seed)
    n_pos = int(round(initial_split * n_agents))
    x0 = np.concatenate([
        rng.normal(1.0, 0.08, n_pos),
        rng.normal(-1.0, 0.08, n_agents - n_pos),
    ])
    rng.shuffle(x0)
    tilts = rng.normal(params.h, tilt_spread, n_agents)

    n = int(round(t_end / dt)) + 1
    t = np.linspace(0.0, dt * (n - 1), n)
    xs = np.empty((n, n_agents))
    vs = np.empty((n, n_agents))
    xs[0], vs[0] = x0, 0.0

    def deriv(x, v):
        social = coupling * (x.mean() - x)
        dv = -params.gamma * v - potential_derivative(x, a=params.a, h=tilts) + social
        return v, dv

    for i in range(n - 1):
        x, v = xs[i], vs[i]
        k1x, k1v = deriv(x, v)
        k2x, k2v = deriv(x + 0.5 * dt * k1x, v + 0.5 * dt * k1v)
        k3x, k3v = deriv(x + 0.5 * dt * k2x, v + 0.5 * dt * k2v)
        k4x, k4v = deriv(x + dt * k3x, v + dt * k3v)
        xs[i + 1] = x + (dt / 6.0) * (k1x + 2 * k2x + 2 * k3x + k4x)
        vs[i + 1] = v + (dt / 6.0) * (k1v + 2 * k2v + 2 * k3v + k4v)

    return CommunityResult(t=t, x=xs, v=vs, coupling=coupling)


# ---------------------------------------------------------------------------
# Kuramoto synchronisation
# ---------------------------------------------------------------------------

@dataclass
class KuramotoResult:
    t: np.ndarray
    theta: np.ndarray      # shape (n_times, n_agents)
    order_parameter: np.ndarray
    coupling: float

    def summary(self) -> dict:
        return {
            "coupling": self.coupling,
            "final_order_parameter": float(self.order_parameter[-1]),
            "mean_order_parameter_last_quarter": float(
                np.mean(self.order_parameter[3 * len(self.t) // 4:])
            ),
        }


def order_parameter(theta: np.ndarray) -> float:
    """R = |mean(exp(i theta))| in [0, 1]: 0 = incoherent, 1 = locked."""
    return float(np.abs(np.mean(np.exp(1j * np.asarray(theta, dtype=float)))))


def simulate_kuramoto(
    n_agents: int = 80,
    coupling: float = 1.5,
    t_end: float = 30.0,
    dt: float = 0.02,
    frequency_spread: float = 0.5,
    seed: int = 11,
) -> KuramotoResult:
    """d(theta_i)/dt = omega_i + (K/N) * sum_j sin(theta_j - theta_i).

    Uses the mean-field identity sum_j sin(theta_j - theta_i)
    = N * R * sin(psi - theta_i) so each step is O(N), not O(N^2).
    """
    if n_agents < 2:
        raise ValueError("need at least 2 agents")
    rng = np.random.default_rng(seed)
    omega = rng.normal(0.0, frequency_spread, n_agents)
    theta = rng.uniform(-np.pi, np.pi, n_agents)

    n = int(round(t_end / dt)) + 1
    t = np.linspace(0.0, dt * (n - 1), n)
    thetas = np.empty((n, n_agents))
    thetas[0] = theta

    def deriv(th):
        z = np.mean(np.exp(1j * th))
        return omega + coupling * np.abs(z) * np.sin(np.angle(z) - th)

    for i in range(n - 1):
        th = thetas[i]
        k1 = deriv(th)
        k2 = deriv(th + 0.5 * dt * k1)
        k3 = deriv(th + 0.5 * dt * k2)
        k4 = deriv(th + dt * k3)
        thetas[i + 1] = th + (dt / 6.0) * (k1 + 2 * k2 + 2 * k3 + k4)

    r = np.array([order_parameter(row) for row in thetas])
    return KuramotoResult(t=t, theta=thetas, order_parameter=r, coupling=coupling)
