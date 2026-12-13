import chess

PROMOTIONS = [None, chess.QUEEN, chess.ROOK, chess.BISHOP, chess.KNIGHT]
PROMO_TO_INDEX = {p: i for i, p in enumerate(PROMOTIONS)}
ACTION_SIZE = 64 * 64 * 5

def encode_move(move: chess.Move) -> int:
    promo = PROMO_TO_INDEX.get(move.promotion, 0)
    return (move.from_square * 64 + move.to_square) * 5 + promo

def decode_action(action: int) -> chess.Move:
    base, promo_idx = divmod(int(action), 5)
    from_sq, to_sq = divmod(base, 64)
    promotion = PROMOTIONS[promo_idx]
    return chess.Move(from_sq, to_sq, promotion=promotion)

def legal_action_mask(board: chess.Board):
    import numpy as np
    mask = np.zeros(ACTION_SIZE, dtype=np.bool_)
    for move in board.legal_moves:
        mask[encode_move(move)] = True
    return mask
