import chess
from chess_ai.search.mcts import MCTS

def play_game(white_model, black_model, device="cpu", simulations=32, max_plies=240):
    board = chess.Board()
    for _ in range(max_plies):
        if board.is_game_over(claim_draw=True):
            break
        model = white_model if board.turn == chess.WHITE else black_model
        search = MCTS(model, device, simulations, dirichlet_epsilon=0.0)
        probs, _ = search.run(board, add_root_noise=False, temperature=0.05)
        if not probs:
            break
        move = max(probs, key=probs.get)
        board.push(move)
    if not board.is_game_over(claim_draw=True):
        return 0.5
    result = board.result(claim_draw=True)
    return {"1-0": 1.0, "1/2-1/2": 0.5, "0-1": 0.0}[result]

def evaluate_candidate(candidate, incumbent, device="cpu", games=12, simulations=32):
    scores = []
    for i in range(games):
        if i % 2 == 0:
            score = play_game(candidate, incumbent, device, simulations)
        else:
            score = 1.0 - play_game(incumbent, candidate, device, simulations)
        scores.append(score)
    return sum(scores) / max(len(scores), 1), scores
