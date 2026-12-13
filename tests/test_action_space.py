import chess
from chess_ai.environment.action_space import encode_move, decode_action

def test_initial_legal_moves_roundtrip():
    board = chess.Board()
    for move in board.legal_moves:
        assert decode_action(encode_move(move)) == move
