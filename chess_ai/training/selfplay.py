import numpy as np
import chess
from chess_ai.environment.encoding import encode_board
from chess_ai.environment.action_space import ACTION_SIZE
from chess_ai.search.mcts import MCTS
from chess_ai.opening.memory import OpeningObservation


def play_self_game(model, device, simulations=32, c_puct=1.5,
                   max_plies=240, temperature_moves=12,
                   dirichlet_alpha=0.3, dirichlet_epsilon=0.20,
                   opening_memory=None, start_fen=None,
                   exclude_truncated=False):
    """Play one MUSE self-play game.

    Opening experience is recorded only when the game reaches a rules-defined
    terminal state. A max-ply/search truncation is not treated as a draw in
    OpeningMemory, even though the existing value-target pipeline keeps its
    historical draw target for truncated games.
    """
    board = chess.Board(start_fen) if start_fen else chess.Board()
    model.eval()  # MCTS inference uses BatchNorm in evaluation mode.
    trajectory = []
    opening_observations = []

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

        # Snapshot the position before the selected move is pushed.
        if opening_memory is not None and ply < opening_memory.max_plies:
            opening_observations.append(OpeningObservation(
                fen=board.fen(),
                move_uci=move.uci(),
                turn="w" if board.turn == chess.WHITE else "b",
                ply=ply,
            ))
        board.push(move)

    terminal = board.is_game_over(claim_draw=True)
    if terminal:
        result = board.result(claim_draw=True)
        result_white = {"1-0": 1.0, "0-1": -1.0, "1/2-1/2": 0.0}[result]
        # Do not contaminate opening W/D/L statistics with truncated games.
        if opening_memory is not None and opening_observations:
            opening_memory.record_game(opening_observations, result_white)
    else:
        if exclude_truncated:
            # Truncated games carry no result label; do not teach them as draws.
            return [], board
        # Preserve the current training-target convention for truncated games.
        # This draw label is not added to OpeningMemory.
        result_white = 0.0

    samples = []
    for state, policy, turn in trajectory:
        value = result_white if turn == chess.WHITE else -result_white
        samples.append((state, policy, value))
    return samples, board
