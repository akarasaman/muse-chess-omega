import chess

def new_game():
    return chess.Board()

def terminal_value_for_side_to_move(board: chess.Board):
    """Return value from side-to-move perspective, or None if non-terminal."""
    if not board.is_game_over(claim_draw=True):
        return None
    result = board.result(claim_draw=True)
    if result == "1/2-1/2":
        return 0.0
    winner = chess.WHITE if result == "1-0" else chess.BLACK
    return 1.0 if board.turn == winner else -1.0

def outcome_for_white(board: chess.Board):
    result = board.result(claim_draw=True)
    return {"1-0": 1.0, "0-1": -1.0, "1/2-1/2": 0.0, "*": 0.0}[result]
