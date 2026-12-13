import numpy as np
import chess

PIECE_ORDER = [
    (chess.WHITE, chess.PAWN), (chess.WHITE, chess.KNIGHT),
    (chess.WHITE, chess.BISHOP), (chess.WHITE, chess.ROOK),
    (chess.WHITE, chess.QUEEN), (chess.WHITE, chess.KING),
    (chess.BLACK, chess.PAWN), (chess.BLACK, chess.KNIGHT),
    (chess.BLACK, chess.BISHOP), (chess.BLACK, chess.ROOK),
    (chess.BLACK, chess.QUEEN), (chess.BLACK, chess.KING),
]
OBSERVATION_PLANES = 18

def encode_board(board: chess.Board) -> np.ndarray:
    """18 x 8 x 8 float32 tensor; square indexing is a1=0 ... h8=63."""
    x = np.zeros((OBSERVATION_PLANES, 8, 8), dtype=np.float32)
    for plane, (color, piece_type) in enumerate(PIECE_ORDER):
        for sq in board.pieces(piece_type, color):
            x[plane, chess.square_rank(sq), chess.square_file(sq)] = 1.0
    x[12].fill(1.0 if board.turn == chess.WHITE else 0.0)
    castling = [
        board.has_kingside_castling_rights(chess.WHITE),
        board.has_queenside_castling_rights(chess.WHITE),
        board.has_kingside_castling_rights(chess.BLACK),
        board.has_queenside_castling_rights(chess.BLACK),
    ]
    for idx, has_right in enumerate(castling):
        x[13 + idx].fill(1.0 if has_right else 0.0)
    if board.ep_square is not None:
        x[17, chess.square_rank(board.ep_square), chess.square_file(board.ep_square)] = 1.0
    return x
