import numpy as np
import chess
from chess_ai.environment.encoding import encode_board
from chess_ai.environment.action_space import ACTION_SIZE
from chess_ai.search.mcts import MCTS

def play_self_game(model, device, simulations=32, c_puct=1.5,
                   max_plies=240, temperature_moves=12,
                   dirichlet_alpha=0.3, dirichlet_epsilon=0.20):
    board = chess.Board()
    model.eval()  # MCTS inference uses BatchNorm in evaluation mode.
    trajectory = []
    for ply in range(max_plies):
        if board.is_game_over(claim_draw=True):
            break
        search = MCTS(model, device, simulations, c_puct,
                      dirichlet_alpha, dirichlet_epsilon)
        temp = 1.0 if ply < temperature_moves else 0.05
        probs, _ = search.run(board, add_root_noise=True, temperature=temp)
        if not probs:
            break
        # Keep policy targets sparse on disk/RAM; densify only when forming a training batch.
        from chess_ai.environment.action_space import encode_move
        sparse_policy = [(encode_move(move), float(prob)) for move, prob in probs.items()]
        trajectory.append((encode_board(board), sparse_policy, board.turn))
        moves = list(probs.keys())
        p = np.asarray([probs[m] for m in moves], dtype=np.float64)
        p /= p.sum()
        move = moves[int(np.random.choice(len(moves), p=p))]
        board.push(move)

    if not board.is_game_over(claim_draw=True):
        # A max-ply truncation is scored as a draw to keep the target explicit.
        result_white = 0.0
    else:
        result = board.result(claim_draw=True)
        result_white = {"1-0": 1.0, "0-1": -1.0, "1/2-1/2": 0.0}[result]

    samples = []
    for state, policy, turn in trajectory:
        value = result_white if turn == chess.WHITE else -result_white
        samples.append((state, policy, value))
    return samples, board
