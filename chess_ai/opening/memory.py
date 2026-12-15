"""Opening experience memory from MUSE self-play.

Schema v2 stores observations from both completed and truncated games.
Unresolved games contribute visits and game counts, but never W/D/L results.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
import math
import os
from pathlib import Path
import tempfile
from typing import Iterable, Literal

Turn = Literal["w", "b"]
_COUNTERS = ("visits", "games", "wins", "draws", "losses", "unresolved_games")
_OUTCOMES = ("wins", "draws", "losses", "unresolved_games")


@dataclass(frozen=True, slots=True)
class OpeningObservation:
    fen: str
    move_uci: str
    turn: Turn
    ply: int

    def __post_init__(self):
        if not isinstance(self.fen, str) or not self.fen.strip():
            raise ValueError("fen must be a non-empty string")
        if not isinstance(self.move_uci, str) or not self.move_uci.strip():
            raise ValueError("move_uci must be a non-empty UCI string")
        if self.turn not in ("w", "b"):
            raise ValueError("turn must be 'w' or 'b'")
        if isinstance(self.ply, bool) or not isinstance(self.ply, int) or self.ply < 0:
            raise ValueError("ply must be a non-negative integer")


def position_key(fen: str) -> str:
    """Keep placement, turn, castling, en-passant and halfmove clock."""
    if not isinstance(fen, str):
        raise ValueError("fen must be a string")
    fields = fen.strip().split()
    if len(fields) not in (4, 5, 6):
        raise ValueError("FEN must contain 4, 5, or 6 fields")
    if len(fields) == 4:
        fields.append("0")
    return " ".join(fields[:5])


class OpeningMemory:
    SCHEMA_VERSION = 2

    def __init__(self, max_plies: int = 20):
        if isinstance(max_plies, bool) or not isinstance(max_plies, int) or max_plies < 1:
            raise ValueError("max_plies must be a positive integer")
        self.max_plies = max_plies
        self._positions: dict[str, dict] = {}
        self._game_ids: set[str] = set()

    def __len__(self):
        return len(self._positions)

    @property
    def total_visits(self):
        return sum(p["visits"] for p in self._positions.values())

    @property
    def total_games(self):
        """Number of unique self-play game IDs accepted by this memory."""
        return len(self._game_ids)

    def record_game(self, observations: Iterable[OpeningObservation],
                    result_white: float | None, game_id: str) -> int:
        """Record one self-play game.

        result_white is +1 for a White win, 0 for a draw, -1 for a Black win.
        None means the game was truncated or otherwise unresolved.
        Reusing a game_id is rejected to prevent duplicate aggregation.
        """
        if not isinstance(game_id, str) or not game_id.strip():
            raise ValueError("game_id must be a non-empty string")
        game_id = game_id.strip()
        if game_id in self._game_ids:
            raise ValueError(f"duplicate game_id: {game_id}")

        if result_white is None:
            result = None
        else:
            if isinstance(result_white, bool):
                raise ValueError("result_white must be -1, 0, 1, or None")
            try:
                result = float(result_white)
            except (TypeError, ValueError) as exc:
                raise ValueError("result_white must be -1, 0, 1, or None") from exc
            if not math.isfinite(result) or result not in (-1.0, 0.0, 1.0):
                raise ValueError("result_white must be -1, 0, 1, or None")

        items = list(observations)
        if any(not isinstance(x, OpeningObservation) for x in items):
            raise TypeError("observations must contain OpeningObservation objects")

        # Validate and normalize the entire game before mutating any counters.
        normalized = []
        for obs in items:
            if obs.ply >= self.max_plies:
                continue
            key = position_key(obs.fen)
            if key.split()[1] != obs.turn:
                raise ValueError("observation turn does not match FEN side to move")
            normalized.append((key, obs))

        touched_positions, touched_moves = set(), set()
        recorded = 0
        for key, obs in normalized:
            pos = self._positions.setdefault(key, {
                "fen": obs.fen, "visits": 0, "games": 0,
                "wins": 0, "draws": 0, "losses": 0, "unresolved_games": 0,
                "moves": {}
            })
            stats = pos["moves"].setdefault(obs.move_uci, {
                "visits": 0, "games": 0, "wins": 0, "draws": 0,
                "losses": 0, "unresolved_games": 0
            })
            pos["visits"] += 1
            stats["visits"] += 1
            touched_positions.add(key)
            touched_moves.add((key, obs.move_uci))
            recorded += 1

        # Outcomes/game counts are per unique position/action per game;
        # visits retain every actual occurrence in the recorded trajectory.
        for key in touched_positions:
            pos = self._positions[key]
            pos["games"] += 1
            if result is None:
                pos["unresolved_games"] += 1
            else:
                score = result if key.split()[1] == "w" else -result
                outcome = "wins" if score > 0 else "losses" if score < 0 else "draws"
                pos[outcome] += 1

        for key, move in touched_moves:
            stats = self._positions[key]["moves"][move]
            stats["games"] += 1
            if result is None:
                stats["unresolved_games"] += 1
            else:
                # Position keys contain the side to move, which is the
                # perspective of the player who selected the move.
                score = result if key.split()[1] == "w" else -result
                outcome = "wins" if score > 0 else "losses" if score < 0 else "draws"
                stats[outcome] += 1

        self._game_ids.add(game_id)
        return recorded

    def get_position(self, fen: str):
        pos = self._positions.get(position_key(fen))
        if pos is None:
            return None
        return {
            "fen": pos["fen"],
            **{name: pos[name] for name in _COUNTERS},
            "moves": {m: dict(s) for m, s in pos["moves"].items()}
        }

    def ranked_moves(self, fen: str, min_visits: int = 1):
        if isinstance(min_visits, bool) or not isinstance(min_visits, int) or min_visits < 1:
            raise ValueError("min_visits must be a positive integer")
        pos = self.get_position(fen)
        if pos is None:
            return []
        rows = []
        for move, stats in pos["moves"].items():
            if stats["visits"] < min_visits:
                continue
            resolved = stats["wins"] + stats["draws"] + stats["losses"]
            score_rate = ((stats["wins"] + 0.5 * stats["draws"]) / resolved
                          if resolved else None)
            rows.append({"move_uci": move, **stats,
                         "resolved_games": resolved, "score_rate": score_rate})
        return sorted(rows, key=lambda x: (
            x["resolved_games"],
            x["score_rate"] if x["score_rate"] is not None else -1.0,
            x["visits"]), reverse=True)

    def summary(self):
        return {
            "schema_version": self.SCHEMA_VERSION,
            "max_plies": self.max_plies,
            "positions": len(self),
            "distinct_moves": sum(len(p["moves"]) for p in self._positions.values()),
            "total_visits": self.total_visits,
            "total_games": self.total_games,
            "resolved_position_games": sum(
                p["wins"] + p["draws"] + p["losses"]
                for p in self._positions.values()
            ),
            "unresolved_position_games": sum(
                p["unresolved_games"] for p in self._positions.values()
            ),
        }

    def to_dict(self):
        positions = {}
        for key in sorted(self._positions):
            p = self._positions[key]
            positions[key] = {
                "fen": p["fen"],
                **{name: p[name] for name in _COUNTERS},
                "moves": {m: {name: p["moves"][m][name] for name in _COUNTERS}
                          for m in sorted(p["moves"])}
            }
        return {
            "schema_version": self.SCHEMA_VERSION,
            "max_plies": self.max_plies,
            "game_ids": sorted(self._game_ids),
            "positions": positions,
        }

    def save(self, path):
        """Atomically replace the JSON snapshot."""
        dst = Path(path)
        dst.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(self.to_dict(), ensure_ascii=False, indent=2, sort_keys=True)
        tmp = None
        try:
            with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=dst.parent,
                    prefix=f".{dst.name}.", suffix=".tmp", delete=False) as f:
                tmp = f.name
                f.write(payload)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, dst)
            tmp = None
        finally:
            if tmp is not None:
                try:
                    os.unlink(tmp)
                except FileNotFoundError:
                    pass

    @staticmethod
    def _validate_stats(stats, *, label: str):
        if not isinstance(stats, dict) or set(stats) != set(_COUNTERS):
            raise ValueError(f"invalid {label} counters")
        for name in _COUNTERS:
            value = stats[name]
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{label} counters must be non-negative integers")
        if stats["games"] > stats["visits"]:
            raise ValueError(f"inconsistent {label} visit/game counters")
        if stats["games"] != sum(stats[name] for name in _OUTCOMES):
            raise ValueError(f"inconsistent {label} outcome counters")

    @staticmethod
    def _add_stats(target, source):
        for name in _COUNTERS:
            target[name] += source[name]

    def load(self, path, *, merge: bool = False):
        """Load a v2 snapshot; optionally merge only when game IDs are disjoint."""
        src = Path(path)
        if not src.exists():
            return 0
        try:
            data = json.loads(src.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ValueError(f"could not read opening memory: {src}") from exc
        if not isinstance(data, dict):
            raise ValueError("invalid opening memory snapshot")

        # A v1 file with no positions is known to contain no observations and
        # can be safely treated as an empty v2 snapshot. Non-empty v1 files
        # cannot be migrated because their W/D/L counters may be visit-based.
        if data.get("schema_version") == 1:
            if data.get("positions") == {} and data.get("max_plies") == self.max_plies:
                data = {
                    "schema_version": self.SCHEMA_VERSION,
                    "max_plies": self.max_plies,
                    "game_ids": [],
                    "positions": {},
                }
            else:
                raise ValueError(
                    "non-empty v1 snapshots cannot be migrated safely; "
                    "their repeated-observation W/D/L counts are ambiguous"
                )
        if data.get("schema_version") != self.SCHEMA_VERSION:
            raise ValueError("unsupported opening memory schema")
        if data.get("max_plies") != self.max_plies:
            raise ValueError("max_plies mismatch")

        game_ids = data.get("game_ids")
        if (not isinstance(game_ids, list) or
                any(not isinstance(g, str) or not g.strip() or g != g.strip()
                    for g in game_ids) or
                len(set(game_ids)) != len(game_ids)):
            raise ValueError("game_ids must be a list of unique trimmed non-empty strings")

        raw = data.get("positions")
        if not isinstance(raw, dict):
            raise ValueError("positions must be an object")

        checked = {}
        pos_fields = {"fen", *_COUNTERS, "moves"}
        for key, p in raw.items():
            if not isinstance(key, str) or not isinstance(p, dict) or set(p) != pos_fields:
                raise ValueError("invalid position record")
            if not isinstance(p["fen"], str) or position_key(p["fen"]) != key:
                raise ValueError("position key/FEN mismatch")
            self._validate_stats({name: p[name] for name in _COUNTERS}, label="position")
            if not isinstance(p["moves"], dict) or not p["moves"]:
                raise ValueError("invalid move records")
            moves = {}
            for move, stats in p["moves"].items():
                if not isinstance(move, str) or not move.strip():
                    raise ValueError("invalid move key")
                self._validate_stats(stats, label="move")
                moves[move] = {name: stats[name] for name in _COUNTERS}
            if sum(stats["visits"] for stats in moves.values()) != p["visits"]:
                raise ValueError("position/move visit totals do not match")
            checked[key] = {
                "fen": p["fen"],
                **{name: p[name] for name in _COUNTERS},
                "moves": moves,
            }

        incoming_ids = set(game_ids)
        if merge:
            overlap = self._game_ids.intersection(incoming_ids)
            if overlap:
                sample = sorted(overlap)[0]
                raise ValueError(f"cannot merge snapshots with overlapping game_id: {sample}")
            for key, incoming in checked.items():
                if key not in self._positions:
                    self._positions[key] = incoming
                    continue
                current = self._positions[key]
                self._add_stats(current, incoming)
                for move, incoming_stats in incoming["moves"].items():
                    if move not in current["moves"]:
                        current["moves"][move] = incoming_stats
                    else:
                        self._add_stats(current["moves"][move], incoming_stats)
            self._game_ids.update(incoming_ids)
        else:
            self._positions = checked
            self._game_ids = incoming_ids
        return len(checked)
