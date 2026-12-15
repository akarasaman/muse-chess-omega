import unittest
from unittest.mock import patch

import chess

from chess_ai.opening.memory import OpeningMemory
from chess_ai.training import selfplay


class DummyModel:
    def eval(self):
        return self


class ForcedMoveSearch:
    sequence = []

    def __init__(self, *args, **kwargs):
        pass

    def run(self, board, add_root_noise=True, temperature=1.0):
        uci = self.sequence.pop(0)
        move = chess.Move.from_uci(uci)
        if move not in board.legal_moves:
            raise AssertionError(f"test move is illegal in current position: {uci}")
        return {move: 1.0}, None


class SelfPlayOpeningMemoryTests(unittest.TestCase):
    def test_terminal_game_records_mover_perspective(self):
        # Fool's Mate: White loses. All four selected opening moves are recorded.
        ForcedMoveSearch.sequence = ["f2f3", "e7e5", "g2g4", "d8h4"]
        memory = OpeningMemory(max_plies=10)
        with patch.object(selfplay, "MCTS", ForcedMoveSearch):
            samples, board = selfplay.play_self_game(
                DummyModel(), "cpu", max_plies=10,
                opening_memory=memory, game_id="fools-mate",
            )

        self.assertTrue(board.is_checkmate())
        self.assertEqual(len(samples), 4)
        self.assertEqual(memory.total_visits, 4)
        self.assertEqual(memory.total_games, 1)
        start = chess.Board().fen()
        start_move = memory.get_position(start)["moves"]["f2f3"]
        self.assertEqual(start_move["losses"], 1)
        self.assertEqual(start_move["unresolved_games"], 0)

    def test_truncated_game_records_unresolved_experience(self):
        ForcedMoveSearch.sequence = ["f2f3", "e7e5"]
        memory = OpeningMemory(max_plies=10)
        with patch.object(selfplay, "MCTS", ForcedMoveSearch):
            samples, board = selfplay.play_self_game(
                DummyModel(), "cpu", max_plies=2,
                opening_memory=memory, game_id="max-ply-truncated",
            )

        self.assertFalse(board.is_game_over(claim_draw=True))
        self.assertEqual(len(samples), 2)
        self.assertEqual(memory.total_visits, 2)
        self.assertEqual(memory.total_games, 1)
        start = chess.Board().fen()
        start_move = memory.get_position(start)["moves"]["f2f3"]
        self.assertEqual(start_move["visits"], 1)
        self.assertEqual(start_move["games"], 1)
        self.assertEqual(start_move["unresolved_games"], 1)
        self.assertEqual(start_move["wins"] + start_move["draws"] + start_move["losses"], 0)
        # Existing policy/value training convention remains draw for truncations.
        self.assertTrue(all(sample[2] == 0.0 for sample in samples))


if __name__ == "__main__":
    unittest.main()
