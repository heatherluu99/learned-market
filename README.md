# Millbrook Market: A Closed-Loop Multi-Agent Environment for Behavioral Fidelity

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Tests](https://img.shields.io/badge/Tests-358%20Passed-success.svg)]()
[![Live Demo](https://img.shields.io/badge/Live%20Demo-Open%20the%20environment-111111.svg)](https://learned-market-five.vercel.app)

[Millbrook Market live demo](https://learned-market-five.vercel.app)

## System Architecture & RL Dynamics

The environment runs 100 buyers and up to 40 sellers. Everything each side does changes what the other side faces next week.

```mermaid
flowchart LR
  B["BUYER (Agent)<br/>budget, taste, memory"]
  S["SELLER (Environment)<br/>posted price, capital"]
  L["SELLER LEARNS<br/>hill-climb, bandit, Q-network"]
  E["MARKET DYNAMICS<br/>entry / exit based on capital"]

  B -- "Action: Buy/Skip" --> S
  S -- "Reward: Profit" --> L
  L -- "State Update: New Price" --> B
  S -- "Survival" --> E
  E -- "Observation: Available Shelf" --> B
  B -- "State Update: Loyalty" --> B
```

### The Asymmetric Learning Loop

**Sellers (Reinforcement Learners):** Optimize for long-horizon return. Action space is discrete price multipliers. Policy is updated via Q-learning (γ = 0.9, ~10-week horizon), balancing exploration (ε-greedy, UCB1, LinUCB) with exploitation.

**Buyers (Stateful Policies):** Buyers have state and a policy but no reward function. They are hand-written rules, distilled networks, or LLMs. This distinction is load-bearing: we test whether a copied policy drifts under its own generated observations, not whether it maximizes a reward.

**State Persistence:** Loyalty (Guadagni & Little, 1983), capital, and the seller set carry across weeks. Only budget and inventory reset.

## Key Empirical Findings

**1. Directional Agreement Fails to Discriminate Calibration Quality**

Across 3,289 purchase occasions (`Ecdat::Cracker` scanner panel), all evaluated specifications recover the correct directional signs across all four behavioral mechanisms, rendering sign consistency non-discriminative. Under proper predictive and distributional metrics, however, the LLM agent substantially underperforms both a marginal baseline and a conditional choice model:

| Specification | Distance to Empirical Distribution | Log-Loss |
| :--- | :---: | :---: |
| Marginal brand shares | 0.1256 | 1.0696 |
| Conditional choice model | 0.0404 | 0.7739 |
| LLM agent | 0.2448 | 1.8966 |

**2. Aggregate Distributional Fidelity Does Not Imply Individual-Level Validity**

A marginal specification invariant to household heterogeneity matches aggregate choice shares nearly as closely as an individual-conditional model (0.0035 vs. 0.0015), while incurring roughly twice the household-level error. Evaluating synthetic consumers solely on aggregate distributional fit therefore masks a fundamental lack of individual-level behavioral identification.

**3. Latent State Tracking in Dynamic Settings Requires Empirical Calibration**

In dynamic environments, unobserved latent states are inherently difficult to track and identify through ungrounded simulation alone. Extending LLM agents to sequential decision settings therefore necessitates systematic calibration against real-world empirical data to constrain state drift and preserve out-of-sample validity.

> *For full experimental details across all 11 phases—including RL baseline comparisons and memory stability—see [`docs/phase_specifications.md`](docs/phase_specifications.md).*

## Reproducing the Environment

Every logged run records the commit it ran at. Runs marked `-dirty` were re-run clean and reproduced exactly.

```bash
# 1. Setup environment
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 2. Run test suite (358 tests)
python -m pytest -q

# 3. Execute a specific phase
python experiments/phase8/run_phase8.py

# 4. Rebuild the visualization
python tools/build_combined_viz.py
```

## Repository Structure

- `src/market_sim/`: Core engine, MDP config, bandits, RL implementations, LLM clients.
- `experiments/`: Runnable scripts per phase and per gate.
- `docs/phase_specifications.md`: The pre-registered spec — every gate, correction, and result.
- `experiment_log.csv`: Immutable outputs bound to commit hashes.
