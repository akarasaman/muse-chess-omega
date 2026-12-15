# Self-play opening memory — v0.1

## Purpose

Record MUSE CHESS OMEGA's own opening experience for later analysis. This module does not import external opening knowledge and does not change move selection.

## Data recorded

For each selected move before the configured opening cutoff, the memory stores the position FEN, selected UCI move, mover color, and ply. After a rules-terminated game, the result is converted to the mover's perspective and accumulated as visits, games, wins, draws, and losses.

The FEN key includes piece placement, side to move, castling rights, en-passant square, and halfmove clock. It omits the fullmove number.

## Truncated games

A game is added to opening W/D/L memory only when `python-chess` reports it over with `claim_draw=True`. Reaching `selfplay.max_plies` or stopping because a search returns no policy does not supply a known game result, so those games are excluded from opening W/D/L memory.

The existing policy/value training path still labels a truncated game as a draw. That older behavior is preserved in this change; it is separate from opening-memory statistics and should be evaluated independently.

## Configuration

```yaml
opening_memory:
  enabled: true
  max_plies: 20
  path: data/opening_memory.json
```

Older config files without this section remain compatible and leave the feature disabled.

## Validation

Run the focused tests from the repository root:

```bash
python -m unittest tests.test_opening_memory tests.test_selfplay_opening_memory
```

The tests cover result perspective, persistence, cutoff behavior, a short forced checkmate game, and exclusion of a max-ply-truncated game.

## Non-goals in v0.1

- No human PGNs or opening books
- No Stockfish or other engine move/evaluation labels
- No change to MCTS priors, PUCT, or policy targets
- No forced opening moves
