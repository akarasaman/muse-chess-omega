import json
import tempfile
import unittest
from pathlib import Path

from chess_ai.opening.memory import OpeningMemory, OpeningObservation, position_key

START = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
AFTER_E4 = "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1"


class OpeningMemoryTests(unittest.TestCase):
    def test_result_is_from_mover_perspective(self):
        m = OpeningMemory()
        m.record_game([
            OpeningObservation(START, "e2e4", "w", 0),
            OpeningObservation(AFTER_E4, "e7e5", "b", 1)
        ], 1, game_id="white-win")
        self.assertEqual(m.ranked_moves(START)[0]["wins"], 1)
        self.assertEqual(m.ranked_moves(AFTER_E4)[0]["losses"], 1)
        self.assertEqual(m.get_position(AFTER_E4)["losses"], 1)

    def test_draw_and_black_win(self):
        m = OpeningMemory()
        obs = [OpeningObservation(START, "d2d4", "w", 0)]
        m.record_game(obs, 0, game_id="draw")
        m.record_game(obs, -1, game_id="black-win")
        self.assertEqual(m.get_position(START)["moves"]["d2d4"], {
            "visits": 2, "games": 2, "wins": 0, "draws": 1,
            "losses": 1, "unresolved_games": 0
        })

    def test_unresolved_game_records_experience_without_wdl(self):
        m = OpeningMemory()
        obs = [
            OpeningObservation(START, "e2e4", "w", 0),
            OpeningObservation(AFTER_E4, "e7e5", "b", 1),
        ]
        m.record_game(obs, None, game_id="truncated")
        p = m.get_position(START)
        self.assertEqual(p["visits"], 1)
        self.assertEqual(p["games"], 1)
        self.assertEqual(p["unresolved_games"], 1)
        self.assertEqual(p["wins"] + p["draws"] + p["losses"], 0)
        move = p["moves"]["e2e4"]
        self.assertEqual(move["unresolved_games"], 1)
        self.assertIsNone(m.ranked_moves(START)[0]["score_rate"])
        self.assertEqual(m.total_games, 1)

    def test_ply_cutoff(self):
        m = OpeningMemory(max_plies=1)
        self.assertEqual(m.record_game([
            OpeningObservation(START, "e2e4", "w", 0),
            OpeningObservation(AFTER_E4, "e7e5", "b", 1)
        ], 0, game_id="cutoff"), 1)

    def test_position_key(self):
        a = "8/8/8/8/8/8/4K3/7k w - - 7 12"
        b = "8/8/8/8/8/8/4K3/7k w - - 7 99"
        c = "8/8/8/8/8/8/4K3/7k w - - 8 12"
        self.assertEqual(position_key(a), position_key(b))
        self.assertNotEqual(position_key(a), position_key(c))

    def test_fen_turn_must_match_observation_turn(self):
        memory = OpeningMemory()
        with self.assertRaisesRegex(ValueError, "does not match"):
            memory.record_game(
                [OpeningObservation(START, "e2e4", "b", 0)],
                1, game_id="bad-turn"
            )
        self.assertEqual(memory.total_games, 0)
        self.assertEqual(memory.total_visits, 0)

    def test_visits_count_occurrences_but_games_and_results_count_once(self):
        m = OpeningMemory()
        m.record_game([
            OpeningObservation(START, "e2e4", "w", 0),
            OpeningObservation(START, "e2e4", "w", 2),
        ], 1, game_id="repeated")
        p = m.get_position(START)
        self.assertEqual(p["visits"], 2)
        self.assertEqual(p["games"], 1)
        self.assertEqual(p["wins"], 1)
        self.assertEqual(p["moves"]["e2e4"]["visits"], 2)
        self.assertEqual(p["moves"]["e2e4"]["games"], 1)
        self.assertEqual(p["moves"]["e2e4"]["wins"], 1)

    def test_rank_filter_and_resolved_score_rate(self):
        m = OpeningMemory()
        m.record_game([OpeningObservation(START, "e2e4", "w", 0)], 1,
                      game_id="resolved")
        m.record_game([OpeningObservation(START, "e2e4", "w", 0)], None,
                      game_id="unresolved")
        self.assertEqual(len(m.ranked_moves(START, min_visits=1)), 1)
        self.assertEqual(m.ranked_moves(START, min_visits=3), [])
        self.assertEqual(m.ranked_moves(START)[0]["score_rate"], 1.0)
        self.assertEqual(m.ranked_moves(START)[0]["unresolved_games"], 1)

    def test_round_trip(self):
        m = OpeningMemory(max_plies=12)
        m.record_game([OpeningObservation(START, "e2e4", "w", 0)], None,
                      game_id="round-trip")
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "opening" / "memory.json"
            m.save(path)
            restored = OpeningMemory(max_plies=12)
            self.assertEqual(restored.load(path), 1)
            self.assertEqual(restored.to_dict(), m.to_dict())

    def test_missing_file(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(OpeningMemory().load(Path(d) / "missing.json"), 0)

    def test_invalid_result_and_game_id(self):
        with self.assertRaises(ValueError):
            OpeningMemory().record_game([], 0.5, game_id="bad-result")
        with self.assertRaises(ValueError):
            OpeningMemory().record_game([], None, game_id=" ")

    def test_invalid_observation(self):
        with self.assertRaises(ValueError):
            OpeningObservation(START, "e2e4", "?", 0)

    def test_duplicate_game_id_is_rejected_without_mutation(self):
        memory = OpeningMemory()
        obs = [OpeningObservation(START, "e2e4", "w", 0)]
        memory.record_game(obs, 1, game_id="same-id")
        before = memory.to_dict()
        with self.assertRaisesRegex(ValueError, "duplicate game_id"):
            memory.record_game(obs, None, game_id="same-id")
        self.assertEqual(memory.to_dict(), before)

    def test_merge_disjoint_snapshots(self):
        left = OpeningMemory()
        right = OpeningMemory()
        left.record_game([OpeningObservation(START, "e2e4", "w", 0)], 1,
                         game_id="game-left")
        right.record_game([OpeningObservation(START, "d2d4", "w", 0)], None,
                          game_id="game-right")
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "right.json"
            right.save(path)
            left.load(path, merge=True)
        p = left.get_position(START)
        self.assertEqual(left.total_games, 2)
        self.assertEqual(p["visits"], 2)
        self.assertEqual(p["games"], 2)
        self.assertEqual(p["wins"], 1)
        self.assertEqual(p["unresolved_games"], 1)
        self.assertIn("d2d4", p["moves"])

    def test_merge_overlapping_snapshots_is_rejected(self):
        left = OpeningMemory()
        right = OpeningMemory()
        obs = [OpeningObservation(START, "e2e4", "w", 0)]
        left.record_game(obs, 1, game_id="shared-game")
        right.record_game(obs, 1, game_id="shared-game")
        before = left.to_dict()
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "right.json"
            right.save(path)
            with self.assertRaisesRegex(ValueError, "overlapping game_id"):
                left.load(path, merge=True)
        self.assertEqual(left.to_dict(), before)

    def test_empty_v1_snapshot_is_safely_accepted(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "old-empty.json"
            path.write_text(json.dumps({
                "schema_version": 1, "max_plies": 20, "positions": {}
            }), encoding="utf-8")
            memory = OpeningMemory()
            self.assertEqual(memory.load(path), 0)
            self.assertEqual(memory.to_dict()["schema_version"], 2)
            self.assertEqual(memory.total_games, 0)

    def test_nonempty_v1_snapshot_is_rejected_explicitly(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "old-nonempty.json"
            path.write_text(json.dumps({
                "schema_version": 1, "max_plies": 20,
                "positions": {"example": {"visits": 1}}
            }), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "non-empty v1 snapshots"):
                OpeningMemory().load(path)


if __name__ == "__main__":
    unittest.main()
