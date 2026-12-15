import tempfile
import unittest
from pathlib import Path

from chess_ai.opening.memory import OpeningMemory, OpeningObservation, position_key

START = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
AFTER_E4 = "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1"


class OpeningMemoryTests(unittest.TestCase):
    def test_result_is_from_mover_perspective(self):
        m = OpeningMemory()
        m.record_game([OpeningObservation(START, "e2e4", "w", 0),
                       OpeningObservation(AFTER_E4, "e7e5", "b", 1)], 1)
        self.assertEqual(m.ranked_moves(START)[0]["wins"], 1)
        self.assertEqual(m.ranked_moves(AFTER_E4)[0]["losses"], 1)

    def test_draw_and_black_win(self):
        m = OpeningMemory()
        obs = [OpeningObservation(START, "d2d4", "w", 0)]
        m.record_game(obs, 0)
        m.record_game(obs, -1)
        self.assertEqual(m.get_position(START)["moves"]["d2d4"],
                         {"visits": 2, "games": 2, "wins": 0, "draws": 1, "losses": 1})

    def test_ply_cutoff(self):
        m = OpeningMemory(max_plies=1)
        self.assertEqual(m.record_game([
            OpeningObservation(START, "e2e4", "w", 0),
            OpeningObservation(AFTER_E4, "e7e5", "b", 1)], 0), 1)

    def test_position_key(self):
        a = "8/8/8/8/8/8/4K3/7k w - - 7 12"
        b = "8/8/8/8/8/8/4K3/7k w - - 7 99"
        c = "8/8/8/8/8/8/4K3/7k w - - 8 12"
        self.assertEqual(position_key(a), position_key(b))
        self.assertNotEqual(position_key(a), position_key(c))

    def test_one_game_count_per_position_and_move(self):
        m = OpeningMemory()
        m.record_game([OpeningObservation(START, "e2e4", "w", 0),
                       OpeningObservation(START, "d2d4", "w", 2)], 0)
        p = m.get_position(START)
        self.assertEqual(p["visits"], 2)
        self.assertEqual(p["games"], 1)
        self.assertEqual(p["moves"]["e2e4"]["games"], 1)

    def test_rank_filter(self):
        m = OpeningMemory()
        m.record_game([OpeningObservation(START, "e2e4", "w", 0)], 1)
        self.assertEqual(len(m.ranked_moves(START, min_visits=1)), 1)
        self.assertEqual(m.ranked_moves(START, min_visits=2), [])

    def test_round_trip(self):
        m = OpeningMemory(max_plies=12)
        m.record_game([OpeningObservation(START, "e2e4", "w", 0)], 0)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "opening" / "memory.json"
            m.save(path)
            restored = OpeningMemory(max_plies=12)
            self.assertEqual(restored.load(path), 1)
            self.assertEqual(restored.to_dict(), m.to_dict())

    def test_missing_file(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(OpeningMemory().load(Path(d) / "missing.json"), 0)

    def test_invalid_result(self):
        with self.assertRaises(ValueError):
            OpeningMemory().record_game([], 0.5)

    def test_invalid_observation(self):
        with self.assertRaises(ValueError):
            OpeningObservation(START, "e2e4", "?", 0)

    def test_merge_is_rejected_without_mutating_memory(self):
        memory = OpeningMemory()
        memory.record_game([OpeningObservation(START, "e2e4", "w", 0)], 1)
        before = memory.to_dict()
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "snapshot.json"
            memory.save(path)
            with self.assertRaisesRegex(ValueError, "merge=True is unsupported"):
                memory.load(path, merge=True)
        self.assertEqual(memory.to_dict(), before)


if __name__ == "__main__":
    unittest.main()
