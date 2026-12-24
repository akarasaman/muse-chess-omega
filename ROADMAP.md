# OMEGA Research Roadmap

> Canonical index for research Phases. Detailed instructions, decisions, and evidence live in linked GitHub Issues and experiment reports.

## Operating model

- GitHub Issues are the durable source of truth for objectives, constraints, protocol, decisions, and completion evidence.
- Every material Phase has one canonical Issue containing enough instructions to resume without chat history.
- Before work, read the Phase Issue and the latest ROADMAP from `main`; verify dependencies and repository state.
- Each Phase uses a dedicated branch: `phase/<phase-id>-<slug>`, created from current `main` after dependencies are satisfied.
- Freeze experimental criteria, configuration, and seeds before observing outcomes. Any later change is a separately versioned protocol.
- Record code commit, configuration, seeds, device, gpu_name, cuda_available, runtime_environment, games_per_minute, sample counts, terminal reasons, artifacts, and deviations.
- If another Issue needs modification, audit it and propose exact changes first. Apply them only after explicit user approval.
- Each Phase ends with a PR linked to its Issue. Human review and explicit human merge are required; never auto-merge.
- Phase workflow status and scientific evidence status are separate concepts.
- Do not infer success from lower loss or a higher decisive-game rate alone.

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

## Research ID policy and crosswalk

Completed historical experiment IDs are immutable. Only unstarted roadmap plans are renumbered to resolve planning collisions. Do not rename or rewrite completed historical experiment records.

| Identifier | Meaning | Status / mapping |
|---|---|---|
| D-22 (historical) | Completed historical diversification experiment | COMPLETED; retain original ID |
| D-23 (historical) | Completed historical experiment record | COMPLETED; retain original ID |
| D-26 / Issue #5 | Stratified start-position generation and Target-distribution bias audit | COMPLETED |
| D-27 / Issue #7 | Placement-selection audit: evaluate diversity and decisiveness separately | PLANNED; next research experiment |
| D-30 | Value discrimination and generalization evaluation (old unstarted D-27) | PLANNED |
| D-31 | History-aware input experiment (old unstarted D-28) | PLANNED |
| D-32 | Measure effects on Policy and MCTS (old unstarted D-29) | PLANNED |

Clarification: old D-28 and old D-29 were unstarted roadmap plans, not historical completed experiments. They are renumbered to D-31 and D-32 respectively. Historical D-22 and D-23 remain unchanged.

## Current roadmap

| Phase | Objective | Status | Depends on |
|---|---|---|---|
| [Phase 0 / #4](https://github.com/akarasaman/muse-chess-omega/issues/4) | Install Issue-driven Research Control | COMPLETED | — |
| [D-26 / #5](https://github.com/akarasaman/muse-chess-omega/issues/5) | Stratified start-position generation and Target-distribution bias audit | COMPLETED | Phase 0 |
| [Phase 1 / #8](https://github.com/akarasaman/muse-chess-omega/issues/8) | Research ID realignment and Issue-driven operating protocol | ACTIVE | Phase 0, D-26 |
| [D-27 / #7](https://github.com/akarasaman/muse-chess-omega/issues/7) | Placement-selection audit (diversity vs decisiveness) | PLANNED | D-26, Phase 1 |
| D-30 | Value discrimination and generalization evaluation | PLANNED | D-27 |
| D-31 | History-aware input experiment | PLANNED | D-30 |
| D-32 | Measure effects on Policy and MCTS | PLANNED | D-30, D-31 |
| Normal-start evaluation | Independent evaluation from standard initial positions | PLANNED | D-32 |

## Current research baseline

- D-26: six D-21A start positions, eight games each (48 total); advantaged side 13 wins, 33 draws, 0 losses, 2 truncations; 46 saved games / 1530 samples; nonzero-label rate 18.5% (D-21A: 33.3%); material reversals 0.
- D-26 conclusion: stratification did not stabilize the Target distribution in this small 48-game / six-position audit. Decisive games were concentrated in div3. Do not adopt the protocol on this evidence; position and seed dependence remain. This is an observed result for the tested positions, not a general claim.
- D-15 onward self-play generation described in the current record ran on the current VM CPU, not Colab or CUDA; record actual runtime for each new run.

## Global constraints

- Preserve the browser app under `web/` unless a specific approved Issue authorizes changes.
- Preserve existing checkpoints, replay buffers, and raw experiment data.
- Stockfish and other external engines may be used for evaluation/reference only, never as Policy/Value training teachers.
- Self-play is the default source of Policy/Value targets. The explicitly approved board-derived Material auxiliary target is the narrow exception.
- Record code commit, configuration, seeds, device/runtime, data split, termination reasons, and artifact locations for every experiment.
- Record negative results and corrections; do not silently rewrite historical conclusions.
- Do not adopt D-27 placement-selection for training until its audit is completed, reviewed, and separately approved.

## Updating this roadmap

Update this file in the same PR that completes or materially changes a Phase. Link the Phase Issue and PR. Do not mark a Phase COMPLETED until its exit criteria and evidence have been reviewed.
