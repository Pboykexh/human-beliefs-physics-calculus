# Human Beliefs Through Physics and Calculus

**Can physics and calculus help us understand human beliefs — and even
define human existence?**

This project explores that question by building a small, runnable
mathematical model: a belief behaves *like* a particle in a potential
landscape, evidence *like* a force, a community *like* coupled
oscillators, and a life *like* a trajectory whose meaning can be
integrated over time.

> **Honest scope, up front.** This is a formalised analogy and a tool
> for thinking — not a proof. It does not prove or disprove God, the
> soul, free will, or any religious claim, and it does not "define"
> human existence in the metaphysical sense. What it does is turn vague
> ideas ("changing your mind is hard", "people pull each other along",
> "a life is more than its endpoint") into equations whose behaviour
> can be simulated, checked, criticised, and — one day — fitted to real
> data. See [`docs/philosophy.md`](docs/philosophy.md) for the careful
> version of this claim.

## The model in one page

One person, one question they hold a belief about:

| Symbol | Meaning in the model | Physics analogue |
|---|---|---|
| `x(t)` | belief position: −1 settled one way, +1 settled the other, 0 = uncertain/in transition | position |
| `v(t) = dx/dt` | how fast the belief is changing | velocity / momentum |
| `V(x) = a(x²−1)² − hx` | cost of holding position `x`; two wells = two settled positions, hill between = cost of changing your mind | potential energy |
| `a` | depth of conviction / height of the barrier | barrier height |
| `h` | prior tilt (upbringing, temperament, past experience) | external field |
| `γ` (gamma) | damping: settling, openness, forgetting | friction |
| `E(t)` | evidence and life events | applied force |
| `u(t)` | deliberate agency — chosen effort, with cost `∫u²dt` | control input |
| `M(t)` | meaning/coherence proxy in [0, 1]: alignment of belief and lived action | — (psychological proxy) |
| `K` | how strongly people pull on each other | coupling constant |

The equations (integrated with classical RK4):

```
V(x)   = a (x² − 1)² − h x
dx/dt  = v
dv/dt  = −γ v − V′(x) + E(t) + u(t) + social(t)
dM/dt  = α · coherence(x, action(t)) − β M
```

And the proposed *definition-by-construction* of a life, offered as a
lens rather than a discovery:

```
existence  ≈  the trajectory (x(t), M(t)) over a lifetime
meaning-weighted lived time  =  ∫ M(t) dt
```

A person is not just where they end up (`x` at the final time); they are
the whole path, including the crossings, the overshoots, and the years
spent coherent or torn. Calculus is the natural language for that:
derivatives for *how fast we are changing*, integrals for *what has
accumulated*.

## What the simulations show

Run them yourself (below); seeded, so numbers reproduce. Headlines from
`results/data/summary.csv`:

1. **Changing your mind has a threshold, not a slope.**
   A weak evidence pulse (amplitude 1.2) moves belief from −1 to about
   −0.74 and it falls back to −1. A stronger pulse (3.0) crosses the
   barrier and settles at +1 — but *overshoots* to ≈1.85 first, then
   oscillates before settling. The model pictures conversion as
   overshoot-and-settle (zeal, then integration), not a smooth slide.
   Slow steady evidence (0.45) that never exceeds the barrier only
   shifts the settled position to ≈−0.94: pressure below threshold
   entrenches rather than converts.
   → `results/plots/02_evidence_pulses.png`

2. **Meaning tracks coherence, not correctness.**
   In the model `M(t)` rises when lived action matches belief and
   decays when they conflict — regardless of which well you are in.
   Living by your belief gives a meaning-weighted time of ≈26.7 over
   the window; being forced to act against it gives ≈1.2. The model
   deliberately cannot say which belief is *true*; it only prices the
   inner cost of the mismatch.
   → `results/plots/03_coherence_and_meaning.png`

3. **Communities polarise or lock in depending on coupling.**
   60 agents split between the wells stay polarised (spread ≈0.99) at
   weak coupling (K = 0.05), barely move at K = 0.6, and collapse to
   consensus (spread ≈0.01) at K = 2.0. Consensus here is a dynamical
   outcome, not evidence of truth — the same equations produce
   consensus around either well.
   → `results/plots/04_community_coupling.png`

4. **Shared rhythm synchronises suddenly.**
   Kuramoto oscillators (shared worship, protest, celebration) stay
   incoherent (order parameter R ≈ 0.06–0.19) at low coupling and lock
   (R ≈ 0.95–0.99) above a critical coupling — a phase transition, the
   same mathematics as fireflies and pacemaker cells.
   → `results/plots/05_kuramoto_synchronisation.png`

5. **A stylised life is a path, not a point.**
   Crisis, conversion, a later doubt, a new community: the trajectory
   crosses once, overshoots, dips in meaning while life reorganises
   around the new belief, then recovers.
   → `results/plots/06_life_trajectory.png`

6. **A position can become untenable.**
   Tilting the landscape hard enough (`h` large) destroys one well
   entirely (saddle-node bifurcation): there is no longer anywhere
   stable to stand on that side. This is the model's picture of "I
   could not believe that anymore, even when I tried."
   → `results/plots/01_potential_landscape.png`

## Quickstart

```bash
pip install -r requirements.txt
python -m unittest discover -s tests -v     # 14 tests
python simulations/run_simulations.py       # regenerates results/
python examples/quickstart.py               # one belief, one pulse
```

```python
from belief_physics import gaussian_pulse, simulate_single

traj = simulate_single(
    t_end=40, x0=-1.0,                       # settled at -1
    evidence=gaussian_pulse(3.0, centre=8, width=1.5),  # a strong event
)
print(traj.summary())
# final_belief ≈ +1 (crossed), transitions = 1,
# existence_integral = meaning-weighted lived time
```

## Repository layout

```
belief_physics/
  model.py        single person: potential, RK4, meaning, integrals
  community.py    coupled double wells + Kuramoto synchronisation
simulations/
  run_simulations.py   all scenarios -> results/data/*.csv, results/plots/*.png
examples/
  quickstart.py
tests/
  test_model.py   equilibria, energy dissipation, thresholds, sync, ...
docs/
  philosophy.md   what this can and cannot claim; how it could be tested
results/
  data/  plots/   generated, seeded, reproducible
```

## Limitations (please read before quoting this project)

- **One dimension.** Real belief is a high-dimensional web; `x` is one
  question at a time.
- **Parameters are illustrative, not measured.** Nobody has fitted
  `a, γ, h` to a real person's longitudinal belief data here. Until
  that is done, every number is a property of the equations, not of
  humans.
- **Meaning is a proxy.** `M(t)` operationalises coherence; it is not
  a measurement of purpose, worth, or spiritual state. A high `∫M dt`
  in this model must never be read as "this life mattered more."
- **Analogy is not identity.** Beliefs are not literally particles;
  there is no conservation law for conviction, and `V(x)` is not
  measured in joules.
- **No metaphysical verdict.** The equations are compatible with many
  worldviews and settle none of them.

## Where this could go

- Fit the model to longitudinal survey/panel data (belief strength over
  time) and test whether double-well dynamics predict transitions
  better than linear/Bayesian updating baselines — the log-odds map
  `x = tanh(L/2)` in `model.py` is included for that comparison.
- Networks instead of mean-field coupling; multiple coupled beliefs
  (a belief *system* as a landscape in n dimensions).
- Agency as optimal control: what is the cheapest `u(t)` that crosses
  a barrier, and who pays the cost — the person, or their community?
- Preregistered predictions: threshold effects, overshoot after
  conversion, hysteresis (the evidence needed to convert exceeds the
  evidence needed to stay converted).

## Licence

MIT — see `LICENSE`. Use it, criticise it, improve it.
