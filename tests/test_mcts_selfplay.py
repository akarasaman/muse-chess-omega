"""Search/self-play/evaluation logic tests using a uniform fake model.

These isolate MCTS backup signs and trajectory plumbing from the neural
network: the fake model returns zero logits and value 0 for every position,
so any preference for a mating move comes from terminal values in search.
Skipped when torch is unavailable.
"""
import chess
import numpy as np
import pytest

torch = pytest.importorskip("torch")

from chess_ai.environment.action_space import ACTION_SIZE
from chess_ai.evaluation.tournament import evaluate_candidate
from chess_ai.search.mcts import MCTS
from chess_ai.training.selfplay import play_self_game


class UniformModel:
    def eval(self):
        return self

    def train(self):
        return self

    def __call__(self, x):
        n = x.shape[0]
        return (
            torch.zeros((n, ACTION_SIZE), dtype=torch.float32),
            torch.zeros((n,), dtype=torch.float32),
        )


def test_mcts_finds_mate_in_one():
    np.random.seed(17)
    board = chess.Board("6k1/5ppp/8/8/8/8/8/3R2K1 w - - 0 1")
    probs, root = MCTS(UniformModel(), simulations=64).run(board, temperature=0.0)
    best = max(probs, key=probs.get)
    assert board.san(best) == "Rd8#"
    # Child value is from the side-to-move (mated) perspective.
    assert root.children[best].value == -1.0


def test_selfplay_and_evaluation_plumbing():
    np.random.seed(17)
    model = UniformModel()
    samples, final = play_self_game(
        model, "cpu", simulations=4, max_plies=20, temperature_moves=4
    )
    assert len(samples) == 20
    assert final.ply() == 20
    for _state, sparse_policy, value in samples:
        assert sum(p for _a, p in sparse_policy) == pytest.approx(1.0)
        assert value == 0.0  # truncated game is scored as a draw

    score, scores = evaluate_candidate(model, model, games=2, simulations=2)
    assert score == 0.5
    assert scores == [0.5, 0.5]

def test_selfplay_start_fen_and_exclude_truncated():
    from chess_ai.model.network import PolicyValueNet
    from chess_ai.training.selfplay import play_self_game
    model = PolicyValueNet(channels=64, residual_blocks=4)
    fen = "r1b1k2r/1pqnbpp1/p2p1n1p/4p3/4P1P1/1NN1B2P/PPPQ1P2/R3KB1R w KQkq - 1 11"
    samples, board = play_self_game(model, "cpu", simulations=4, max_plies=4,
                                    temperature_moves=2, start_fen=fen)
    assert len(samples) == 4
    samples2, board2 = play_self_game(model, "cpu", simulations=4, max_plies=4,
                                      temperature_moves=2, exclude_truncated=True)
    assert samples2 == []
    assert not board2.is_game_over(claim_draw=True)
