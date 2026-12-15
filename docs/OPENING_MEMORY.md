# Self-play opening memory — v0.2

## Purpose

Record MUSE CHESS OMEGA's own opening experience for later analysis. The memory remains observational: it does not import external opening knowledge, change MCTS priors, force moves, or add training targets.

## Data recorded

For each selected move before the configured opening cutoff, the memory stores the position FEN, selected UCI move, mover color, and ply. Both completed and truncated games are retained.

- `visits`: every occurrence of the position/action in the recorded trajectory
- `games`: distinct self-play game IDs that included the position/action
- `wins`, `draws`, `losses`: one result per distinct game, from the mover's perspective
- `unresolved_games`: distinct games that included the position/action but had no known final result

For position-level W/D/L, the perspective is the side to move in that position. Repeated occurrences within one game increase visits, but count only once toward games and outcomes.

The FEN key includes piece placement, side to move, castling rights, en-passant square, and halfmove clock. It omits the fullmove number.

## Truncated games

A game is unresolved when it reaches the configured maximum ply or stops because search returns no policy before a rules-defined terminal state. Its observations still contribute visits, games, and unresolved_games. They do not contribute W/D/L results.

Only rules-terminated games contribute wins, draws, or losses. The score rate in `ranked_moves` uses resolved games only; it is `None` when no resolved result exists.

The existing policy/value training path still labels a truncated game as a draw. That older behavior is preserved in this change; it is separate from opening-memory statistics and should be evaluated independently.

## Game IDs and persistence

Each self-play game receives a unique ID. IDs are stored in the JSON snapshot so duplicate recording is rejected.

The snapshot can be merged with another v2 snapshot only when their game-ID sets are disjoint. If any ID overlaps, merging is rejected before counters are changed. This prevents double-counting a game when combining snapshots.

An empty v1 snapshot (no position records) is accepted as an empty v2 snapshot. Non-empty v1 snapshots are rejected: their W/D/L counters may have counted repeated observations rather than unique games, so a lossless automatic migration cannot be guaranteed. Keep a non-empty v1 file separately for historical reference and start a fresh v2 snapshot.

Writes use an atomic JSON replacement. The CLI saves after each self-play game, so interruption loses at most the game currently in progress.

## Configuration

```yaml
opening_memory:
  enabled: true
  max_plies: 20
  path: data/opening_memory.json
```

Older config files without this section remain compatible and leave the feature disabled.

## Validation

Run the tests from the repository root:

```bash
python -m pytest -q
```

The tests cover mover-perspective results, unresolved games, repeated visits, unique game counts, snapshot round trips, safe merging of disjoint IDs, rejection of overlapping IDs and non-empty v1 snapshots, empty v1 compatibility, a short forced checkmate game, and a max-ply-truncated game.

## Non-goals in v0.2

- No human PGNs or opening books
- No Stockfish or other engine move/evaluation labels
- No change to MCTS priors, PUCT, or policy targets
- No forced opening moves
