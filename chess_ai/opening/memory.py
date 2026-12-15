"""Opening experience memory. Data must come only from MUSE self-play.

This module is observational in v0.1: it records experience but does not
change MCTS priors or force moves.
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
    SCHEMA_VERSION = 1

    def __init__(self, max_plies: int = 20):
        if isinstance(max_plies, bool) or not isinstance(max_plies, int) or max_plies < 1:
            raise ValueError("max_plies must be a positive integer")
        self.max_plies = max_plies
        self._positions: dict[str, dict] = {}

    def __len__(self):
        return len(self._positions)

    @property
    def total_visits(self):
        return sum(p["visits"] for p in self._positions.values())

    def record_game(self, observations: Iterable[OpeningObservation], result_white: float) -> int:
        """Record one game: result_white is +1 White win, 0 draw, -1 Black win."""
        try:
            result = float(result_white)
        except (TypeError, ValueError) as exc:
            raise ValueError("result_white must be -1, 0, or 1") from exc
        if not math.isfinite(result) or result not in (-1.0, 0.0, 1.0):
            raise ValueError("result_white must be -1, 0, or 1")

        items = list(observations)
        if any(not isinstance(x, OpeningObservation) for x in items):
            raise TypeError("observations must contain OpeningObservation objects")

        touched_positions, touched_moves = set(), set()
        recorded = 0
        for obs in items:
            if obs.ply >= self.max_plies:
                continue
            key = position_key(obs.fen)
            score = result if obs.turn == "w" else -result
            outcome = "wins" if score > 0 else "losses" if score < 0 else "draws"
            pos = self._positions.setdefault(key, {
                "fen": obs.fen, "visits": 0, "games": 0, "moves": {}
            })
            stats = pos["moves"].setdefault(obs.move_uci, {
                "visits": 0, "games": 0, "wins": 0, "draws": 0, "losses": 0
            })
            pos["visits"] += 1
            stats["visits"] += 1
            stats[outcome] += 1
            touched_positions.add(key)
            touched_moves.add((key, obs.move_uci))
            recorded += 1

        # A position/action contributes at most one game count per game.
        for key in touched_positions:
            self._positions[key]["games"] += 1
        for key, move in touched_moves:
            self._positions[key]["moves"][move]["games"] += 1
        return recorded

    def get_position(self, fen: str):
        pos = self._positions.get(position_key(fen))
        if pos is None:
            return None
        return {
            "fen": pos["fen"], "visits": pos["visits"], "games": pos["games"],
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
            score_rate = (stats["wins"] + 0.5 * stats["draws"]) / stats["visits"]
            rows.append({"move_uci": move, **stats, "score_rate": score_rate})
        return sorted(rows, key=lambda x: (x["visits"], x["score_rate"]), reverse=True)

    def summary(self):
        return {
            "schema_version": self.SCHEMA_VERSION,
            "max_plies": self.max_plies,
            "positions": len(self),
            "distinct_moves": sum(len(p["moves"]) for p in self._positions.values()),
            "total_visits": self.total_visits,
        }

    def to_dict(self):
        positions = {}
        for key in sorted(self._positions):
            p = self._positions[key]
            positions[key] = {
                "fen": p["fen"], "visits": p["visits"], "games": p["games"],
                "moves": {m: dict(p["moves"][m]) for m in sorted(p["moves"])}
            }
        return {"schema_version": self.SCHEMA_VERSION,
                "max_plies": self.max_plies, "positions": positions}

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

    def load(self, path, *, merge: bool = False):
        """Load a validated snapshot. Missing file means an empty first run."""
        src = Path(path)
        if not src.exists():
            return 0
        try:
            data = json.loads(src.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ValueError(f"could not read opening memory: {src}") from exc
        if not isinstance(data, dict) or data.get("schema_version") != self.SCHEMA_VERSION:
            raise ValueError("unsupported opening memory schema")
        if data.get("max_plies") != self.max_plies:
            raise ValueError("max_plies mismatch")
        raw = data.get("positions")
        if not isinstance(raw, dict):
            raise ValueError("positions must be an object")

        checked = {}
        pos_fields = {"fen", "visits", "games", "moves"}
        move_fields = {"visits", "games", "wins", "draws", "losses"}
        for key, p in raw.items():
            if not isinstance(key, str) or not isinstance(p, dict) or set(p) != pos_fields:
                raise ValueError("invalid position record")
            if not isinstance(p["fen"], str) or position_key(p["fen"]) != key:
                raise ValueError("position key/FEN mismatch")
            if not isinstance(p["moves"], dict) or not p["moves"]:
                raise ValueError("invalid move records")
            moves = {}
            for move, s in p["moves"].items():
                if not isinstance(move, str) or not isinstance(s, dict) or set(s) != move_fields:
                    raise ValueError("invalid move statistics")
                if any(isinstance(v, bool) or not isinstance(v, int) or v < 0 for v in s.values()):
                    raise ValueError("move counters must be non-negative integers")
                if s["visits"] != s["wins"] + s["draws"] + s["losses"] or s["games"] > s["visits"]:
                    raise ValueError("inconsistent move counters")
                moves[move] = dict(s)
            for name in ("visits", "games"):
                if isinstance(p[name], bool) or not isinstance(p[name], int) or p[name] < 0:
                    raise ValueError("position counters must be non-negative integers")
            if p["games"] > p["visits"] or sum(s["visits"] for s in moves.values()) != p["visits"]:
                raise ValueError("inconsistent position counters")
            checked[key] = {"fen": p["fen"], "visits": p["visits"],
                            "games": p["games"], "moves": moves}

        if not merge:
            self._positions = checked
        else:
            for key, incoming in checked.items():
                target = self._positions.setdefault(key, {
                    "fen": incoming["fen"], "visits": 0, "games": 0, "moves": {}
                })
                target["visits"] += incoming["visits"]
                target["games"] += incoming["games"]
                for move, stats in incoming["moves"].items():
                    current = target["moves"].setdefault(move, {
                        "visits": 0, "games": 0, "wins": 0, "draws": 0, "losses": 0
                    })
                    for field, value in stats.items():
                        current[field] += value
        return len(checked)
