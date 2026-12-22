# OMEGA Research Roadmap

> Canonical index for research Phases. Detailed instructions and evidence live in linked GitHub Issues and experiment reports.

## Operating model

- GitHub Issues are the durable source of truth for objectives, constraints, protocol, decisions, and completion evidence.
- Each Phase uses a dedicated branch: `phase/<phase-id>-<slug>`.
- Each Phase ends with a PR linked to its Issue. Human review is required before merge.
- Phase status and scientific evidence status are separate concepts.
- Do not infer success from a lower loss or a higher decisive-game rate alone.

## Phase status

| Status | Meaning |
|---|---|
| PLANNED | Defined but not started |
| ACTIVE | Work is in progress |
| BLOCKED | Cannot proceed until a dependency or decision is resolved |
| COMPLETED | Exit criteria met and reviewed |
| REJECTED | Explicitly stopped with rationale recorded |

## Evidence vocabulary

Use these labels in reports and decisions, not as substitutes for Phase status:

- OBSERVED
- REPRODUCED
- HYPOTHESIS
- UNVERIFIED
- REJECTED
- INCONCLUSIVE

## Current roadmap

| Phase | Objective | Status | Depends on |
|---|---|---|---|
| [Phase 0 / #4](https://github.com/akarasaman/muse-chess-omega/issues/4) | Install Issue-driven Research Control | ACTIVE | — |
| [D-22 / #5](https://github.com/akarasaman/muse-chess-omega/issues/5) | Stratified start-position generation and distribution audit | PLANNED | Phase 0 |
| D-23 | Value discrimination and generalization evaluation | PLANNED | D-22 |
| D-24 | History-aware input experiment | PLANNED | D-23 |
| D-25 | Measure effects on Policy and MCTS | PLANNED | D-23, D-24 |
| Normal-start evaluation | Independent evaluation from standard initial positions | PLANNED | D-25 |

## Current research baseline

- D-19: Target distribution constrains Value scale, while Readout/generalization deficiencies remain.
- D-20: Adding 48 guarantee-6 games did not guarantee better target distribution; nonzero-label rate was 21.0%.
- D-21A: Six randomized start positions, 48 games: advantaged side 19 wins, 27 draws, 2 truncations; nonzero-label rate 33.3%. Group rates ranged from 9.5% to 81.5%.
- D-15 onward self-play generation described in the current record ran on the current VM CPU, not Colab or CUDA; 48 games took approximately 8–11 minutes.

## Global constraints

- Preserve the browser app under `web/` unless a specific approved Issue authorizes changes.
- Preserve existing checkpoints, replay buffers, and raw experiment data.
- Stockfish and other external engines may be used for evaluation/reference only, never as Policy/Value training teachers.
- Self-play is the default source of Policy/Value targets. The explicitly approved board-derived Material auxiliary target is the narrow exception.
- Record code commit, configuration, seeds, device/runtime, data split, termination reasons, and artifact locations for every experiment.
- Record negative results and corrections; do not silently rewrite historical conclusions.

## Updating this roadmap

Update this file in the same PR that completes or materially changes a Phase. Link the Phase Issue and PR. Do not mark a Phase COMPLETED until its exit criteria and evidence have been reviewed.
