"""D-10E exploration-coverage A/B/C/D. No training, candidate_0001 fixed.

Positions: the 33 advantage-side root positions inside the final repetition
cycles of the 10 D-10B threefold-claim games (84 check candidates),
reconstructed with full move history from the D-10B classification records.
Same root-noise seed per position across arms (paired comparison).

Arms (all sims=32 primary, sims=128 sensitivity; epsilon=0.20 root noise,
c_puct=1.5, as in self-play):
  A current: unvisited implicit Q=0
  B parent FPU: unvisited Q = parent raw value
  C forced playouts: root child forced to ceil(sqrt(2*prior*sims)) visits
  D parent FPU + Q shrinkage (pseudo-count 2 toward parent raw value),
    added because standard FPU only affects unvisited children and so
    cannot by itself address 1-visit starvation.

Usage: d10e.py <arm>   -> writes experiments/d10e_<arm>.json
"""
import sys, json, glob
import numpy as np
import torch
import chess

torch.set_num_threads(1)
sys.path.insert(0, "/home/hatch/workspace/muse-chess-omega")
from chess_ai.model.network import PolicyValueNet
from chess_ai.model.checkpoint import load_checkpoint
from chess_ai.search.mcts import MCTS

ARMS = {
    "A": {},
    "B": {"fpu_parent": True},
    "C": {"forced_playouts_k": 2.0},
    "D": {"fpu_parent": True, "q_shrinkage": 2.0},
}
STARTS = {
    "Q_white": "8/8/8/4k3/8/3K4/8/3Q4 w - - 0 1",
    "Q_black": "3q4/8/3k4/8/4K3/8/8/8 b - - 0 1",
    "R_white": "8/8/8/4k3/8/3K4/8/3R4 w - - 0 1",
    "R_black": "3r4/8/3k4/8/4K3/8/8/8 b - - 0 1",
    "QR_white": "8/8/8/4k3/8/3K4/8/3Q3r w - - 0 1",
    "QR_black": "3q3R/8/3k4/8/4K3/8/8/8 b - - 0 1",
}


def load_positions():
    positions = []
    for path in sorted(glob.glob(
            "/home/hatch/workspace/proactivity/2026-12-16-d10b-classification/group*.jsonl")):
        for line in open(path):
            rec = json.loads(line)
            for stat in rec.get("final_cycle_adv_root_stats", []):
                board = chess.Board(STARTS[rec["group"]])
                for san in rec["moves_san"][:stat["ply"]]:
                    board.push_san(san)
                assert (board.turn == chess.WHITE) == (rec["adv_color"] == "w")
                positions.append({
                    "group": rec["group"], "seed": rec["seed"],
                    "ply": stat["ply"], "board": board,
                })
    return positions


def main():
    arm = sys.argv[1]
    model = PolicyValueNet(channels=64, residual_blocks=4)
    load_checkpoint("/home/hatch/workspace/muse-chess-omega/models/checkpoints/candidate_0001.pt",
                    model, map_location="cpu")
    model.eval()
    positions = load_positions()
    rows = []
    for idx, pos in enumerate(positions):
        board = pos["board"]
        for sims in (32, 128):
            np.random.seed(5000 + idx)  # identical root noise across arms
            search = MCTS(model, "cpu", simulations=sims, c_puct=1.5,
                          dirichlet_alpha=0.3, dirichlet_epsilon=0.20,
                          **ARMS[arm])
            probs, root = search.run(board, add_root_noise=True, temperature=0.05)
            children = []
            for move, child in root.children.items():
                piece = board.piece_at(move.from_square)
                after = board.copy(stack=False)
                san = after.san(move)
                after.push(move)
                children.append({
                    "san": san, "piece": piece.symbol().upper(),
                    "prior": round(float(child.prior), 5),
                    "visits": int(child.visit_count),
                    "q_root": round(float(-child.value), 4) if child.visit_count else None,
                    "check": bool(after.is_check()),
                    "capture": bool(board.is_capture(move)),
                })
            top = max(children, key=lambda c: c["visits"])
            rows.append({
                "pos_idx": idx, "group": pos["group"], "seed": pos["seed"],
                "ply": pos["ply"], "fen": board.fen(), "sims": sims,
                "root_raw_value_adv_perspective": round(float(root.raw_value), 4),
                "legal": len(children), "top_move": top["san"],
                "top_visits": top["visits"], "children": children,
            })
        print(arm, idx, pos["group"], pos["seed"], pos["ply"], flush=True)
    out = f"/home/hatch/workspace/muse-chess-omega/experiments/d10e_{arm}.json"
    with open(out, "w") as f:
        json.dump(rows, f, ensure_ascii=False)
    print("wrote", out, len(rows))


if __name__ == "__main__":
    main()
