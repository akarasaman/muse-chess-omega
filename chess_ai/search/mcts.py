import math
import numpy as np
import torch
import chess
from chess_ai.environment.encoding import encode_board
from chess_ai.environment.action_space import encode_move
from chess_ai.environment.game import terminal_value_for_side_to_move
from chess_ai.search.node import Node

class MCTS:
    def __init__(self, model, device="cpu", simulations=32, c_puct=1.5,
                 dirichlet_alpha=0.3, dirichlet_epsilon=0.0, preserve_history=True):
        self.model = model
        self.device = device
        self.simulations = simulations
        self.c_puct = c_puct
        self.dirichlet_alpha = dirichlet_alpha
        self.dirichlet_epsilon = dirichlet_epsilon
        self.preserve_history = preserve_history

    @torch.no_grad()
    def _evaluate(self, board):
        x = torch.from_numpy(encode_board(board)).unsqueeze(0).to(self.device)
        logits, value = self.model(x)
        logits = logits[0].float().cpu().numpy()
        legal = list(board.legal_moves)
        actions = [encode_move(m) for m in legal]
        selected = logits[actions]
        selected = selected - np.max(selected)
        probs = np.exp(selected)
        probs = probs / max(float(probs.sum()), 1e-12)
        return dict(zip(actions, probs)), float(value.item()), legal

    def run(self, board, add_root_noise=False, temperature=1.0):
        root = Node()
        priors, value, legal = self._evaluate(board)
        if not legal:
            return {}, root
        p = np.array([priors[encode_move(m)] for m in legal], dtype=np.float64)
        if add_root_noise and len(legal) > 1:
            noise = np.random.dirichlet([self.dirichlet_alpha] * len(legal))
            p = (1 - self.dirichlet_epsilon) * p + self.dirichlet_epsilon * noise
        for move, prior in zip(legal, p):
            # Immediate checkmate moves must not be buried by a near-zero prior:
            # give them a floor prior so MCTS visits them and the policy target
            # can contain the mating move.
            board.push(move)
            if board.is_checkmate():
                prior = max(float(prior), 0.5)
            board.pop()
            root.children[move] = Node(prior)
        root.visit_count = 1

        for _ in range(self.simulations):
            node = root
            sim_board = board.copy(stack=self.preserve_history)
            path = [node]
            while node.children:
                parent_visits = max(1, node.visit_count)
                move, child = max(
                    node.children.items(),
                    key=lambda item: (
                        -item[1].value
                        + self.c_puct * item[1].prior * math.sqrt(parent_visits) / (1 + item[1].visit_count)
                    )
                )
                sim_board.push(move)
                node = child
                path.append(node)
                terminal = terminal_value_for_side_to_move(sim_board)
                if terminal is not None:
                    leaf_value = terminal
                    break
            else:
                terminal = terminal_value_for_side_to_move(sim_board)
                if terminal is not None:
                    leaf_value = terminal
                else:
                    priors, leaf_value, legal_moves = self._evaluate(sim_board)
                    for move in legal_moves:
                        node.children[move] = Node(priors[encode_move(move)])
            for visited in reversed(path):
                visited.visit_count += 1
                visited.value_sum += leaf_value
                leaf_value = -leaf_value

        counts = {m: child.visit_count for m, child in root.children.items()}
        if temperature <= 1e-6:
            chosen = max(counts, key=counts.get)
            probs = {m: 1.0 if m == chosen else 0.0 for m in counts}
        else:
            vals = np.array([counts[m] for m in counts], dtype=np.float64) ** (1.0 / temperature)
            vals = vals / max(vals.sum(), 1e-12)
            probs = dict(zip(counts.keys(), vals.tolist()))
        return probs, root
