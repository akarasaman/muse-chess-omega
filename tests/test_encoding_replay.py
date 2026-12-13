import chess
import numpy as np

from chess_ai.environment.action_space import ACTION_SIZE, encode_move
from chess_ai.environment.encoding import encode_board
from chess_ai.training.replay_buffer import ReplayBuffer


def test_encode_board_castling_planes():
    x = encode_board(chess.Board())
    assert x.shape == (18, 8, 8)
    # Initial position: all four castling rights present.
    assert [float(x[13 + i, 0, 0]) for i in range(4)] == [1.0, 1.0, 1.0, 1.0]

    board = chess.Board("r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1")
    board.push_uci("e1e2")  # White king move drops both white rights.
    x = encode_board(board)
    assert [float(x[13 + i, 0, 0]) for i in range(4)] == [0.0, 0.0, 1.0, 1.0]


def test_replay_buffer_sample_shapes():
    board = chess.Board()
    move = chess.Move.from_uci("e2e4")
    replay = ReplayBuffer(capacity=10)
    replay.add_game([
        (encode_board(board), [(encode_move(move), 1.0)], 1.0),
        (encode_board(board), [(encode_move(move), 1.0)], -1.0),
    ])
    states, policies, values = replay.sample(2)
    assert states.shape == (2, 18, 8, 8)
    assert policies.shape == (2, ACTION_SIZE)
    assert np.allclose(policies.sum(axis=1), 1.0)
    assert sorted(values.tolist()) == [-1.0, 1.0]
