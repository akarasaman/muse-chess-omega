"""D-10C: Q-value / Value perspective audit. No training, no code changes.

Question: in R_white, MCTS child values were reported around -0.5 while
direct child-position Value (white view) was around +0.6. Is there a sign
bug in backup/selection, or was child.value (side-to-move-at-child
perspective) mislabelled as root/white perspective?

Checks:
1. Stub model with known constant value -> exact backup arithmetic.
2. Terminal moves (mate white/black, stalemate) -> child.value vs Q_root.
3. Real candidate_0001 on R_white pre-repetition position:
   raw network value, white-view conversion, child.value, Q_root=-child.value.
4. History blindness: identical encoding for fresh / threefold-claimable /
   halfmove=100 boards with the same placement+turn+castling+ep.
5. Root Dirichlet noise actually applied in self-play conditions:
   Rc8+ prior/visits distribution over seeds at sims=32.
"""
import sys, json, collections
import numpy as np
import torch
import chess

sys.path.insert(0, "/home/hatch/workspace/muse-chess-omega")
from chess_ai.environment.action_space import ACTION_SIZE
from chess_ai.environment.encoding import encode_board
from chess_ai.environment.game import terminal_value_for_side_to_move
from chess_ai.model.network import PolicyValueNet
from chess_ai.model.checkpoint import load_checkpoint
from chess_ai.search.mcts import MCTS

OUT = {}


class StubModel:
    """Returns zero logits and a constant side-to-move value."""
    def __init__(self, value):
        self.value = value
    def eval(self):
        return self
    def __call__(self, x):
        n = x.shape[0]
        return (torch.zeros((n, ACTION_SIZE), dtype=torch.float32),
                torch.full((n,), self.value, dtype=torch.float32))


# ---- 1. Stub backup arithmetic -------------------------------------------
stub_rows = []
for const in (0.6, -0.6):
    board = chess.Board("5k2/2R5/8/8/8/3K4/8/8 w - - 6 4")
    probs, root = MCTS(StubModel(const), simulations=1).run(board, temperature=0.0)
    visited = [(m, c) for m, c in root.children.items() if c.visit_count]
    assert len(visited) == 1
    move, child = visited[0]
    stub_rows.append({
        "stub_value_stm": const,
        "visited_move": board.san(move),
        "child_value_child_stm_perspective": child.value,
        "q_root_perspective": -child.value,
        "root_visit_count": root.visit_count,
        "root_value_sum": root.value_sum,
        "root_value_diluted": root.value,
        "expected_child_value": const,
        "expected_q_root": -const,
    })
OUT["stub_backup"] = stub_rows

# ---- 2. Terminal moves ----------------------------------------------------
terminal_cases = [
    # name, fen, san of terminal move
    ("white_mates", "6k1/5ppp/8/8/8/8/8/3R2K1 w - - 0 1", "Rd8#"),
    ("black_mates", "3r2k1/8/8/8/8/8/5PPP/6K1 b - - 0 1", "Rd1#"),
    ("white_stalemates_black", "k7/2Q5/8/8/8/8/8/4K3 w - - 0 1", "Qb6"),
    ("black_stalemates_white", "4k3/8/8/8/8/8/2q5/K7 b - - 0 1", "Qb3"),
]
term_rows = []
for name, fen, san in terminal_cases:
    board = chess.Board(fen)
    move = board.parse_san(san)
    board.push(move)
    tv = terminal_value_for_side_to_move(board)
    board.pop()
    probs, root = MCTS(StubModel(0.0), simulations=64).run(board, temperature=0.0)
    child = root.children[move]
    term_rows.append({
        "case": name, "fen": fen, "move": san,
        "root_turn": "w" if board.turn == chess.WHITE else "b",
        "terminal_value_stm_after_move": tv,
        "child_prior": round(child.prior, 4),
        "child_visits": child.visit_count,
        "child_value_child_stm_perspective": child.value,
        "q_root_perspective": -child.value,
        "prior_sum_all_children": round(sum(c.prior for c in root.children.values()), 4),
    })
# Already-terminal root positions: value convention only (no legal search).
for name, fen in [
    ("white_checkmated_root", "6k1/5ppp/8/8/8/8/8/3R2K1 b - - 0 1"),  # placeholder replaced below
]:
    pass
mated = chess.Board("6k1/5ppp/8/8/8/8/8/3R2K1 w - - 0 1")
mated.push_san("Rd8#")
stalemated = chess.Board("k7/2Q5/8/8/8/8/8/4K3 w - - 0 1")
stalemated.push_san("Qb6")
OUT["terminal_moves"] = term_rows
OUT["terminal_roots"] = {
    "black_mated_stm_value": terminal_value_for_side_to_move(mated),
    "black_stalemated_stm_value": terminal_value_for_side_to_move(stalemated),
}

# ---- 3. Real model on R_white ---------------------------------------------
model = PolicyValueNet(channels=64, residual_blocks=4)
load_checkpoint("/home/hatch/workspace/muse-chess-omega/models/checkpoints/candidate_0001.pt",
                model, map_location="cpu")
model.eval()


@torch.no_grad()
def raw_value(board):
    x = torch.from_numpy(encode_board(board)).unsqueeze(0)
    _, v = model(x)
    return float(v.item())


def white_view(board):
    raw = raw_value(board)
    return raw, (raw if board.turn == chess.WHITE else -raw)


root_board = chess.Board("5k2/2R5/8/8/8/3K4/8/3R4 w - - 0 1")  # not used; replaced below
root_board = chess.Board("5k2/2R5/8/8/8/3K4/8/8 w - - 6 4")
raw_root, white_root = white_view(root_board)
OUT["r_white_root"] = {
    "fen": root_board.fen(), "raw_value_stm_white": raw_root,
    "white_view": white_root, "legal_moves": root_board.legal_moves.count(),
}

for sims in (32, 128):
    probs, root = MCTS(model, "cpu", simulations=sims, c_puct=1.5,
                       dirichlet_alpha=0.3, dirichlet_epsilon=0.0).run(
        root_board, add_root_noise=False, temperature=0.05)
    rows = []
    for move, child in root.children.items():
        child_board = root_board.copy()
        san = child_board.san(move)
        child_board.push(move)
        raw_child, white_child = white_view(child_board)
        rows.append({
            "move": san, "prior": round(child.prior, 4),
            "visits": child.visit_count,
            "child_value_black_stm_perspective": round(child.value, 4) if child.visit_count else None,
            "q_root_white_perspective": round(-child.value, 4) if child.visit_count else None,
            "direct_raw_child_black_stm": round(raw_child, 4),
            "direct_white_view_child": round(white_child, 4),
        })
    rows.sort(key=lambda r: -r["visits"])
    OUT[f"r_white_mcts_{sims}"] = {
        "prior_sum": round(sum(c.prior for c in root.children.values()), 4),
        "root_visit_count": root.visit_count,
        "root_value_sum": round(root.value_sum, 4),
        "root_value_diluted": round(root.value, 4),
        "rook_move_visits": sum(r["visits"] for r in rows if r["move"].startswith("R")),
        "rows": rows,
    }

# Black replies after the two checks and after Kc3 (white-view direct Value).
reply_rows = {}
for san in ("Rc8+", "Rf7+", "Kc3"):
    b = root_board.copy()
    b.push_san(san)
    replies = {}
    for reply in b.legal_moves:
        rb = b.copy()
        rsan = rb.san(reply)
        rb.push(reply)
        raw, white = white_view(rb)
        replies[rsan] = {"raw_stm_white": round(raw, 4), "white_view": round(white, 4),
                         "material_white_minus_black": sum(
                             {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3,
                              chess.ROOK: 5, chess.QUEEN: 9}.get(p.piece_type, 0)
                             * (1 if p.color == chess.WHITE else -1)
                             for p in rb.piece_map().values())}
    reply_rows[san] = replies
OUT["r_white_black_replies"] = reply_rows

# ---- 4. History blindness of the 18-plane encoding -------------------------
fresh = chess.Board("8/8/8/8/8/4k3/8/4K2R w - - 0 1")
repeated = fresh.copy()
for san in ("Kd1", "Kd3", "Ke1", "Ke3", "Kd1", "Kd3", "Ke1", "Ke3"):
    repeated.push_san(san)
halfmove100 = chess.Board("8/8/8/8/8/4k3/8/4K2R w - - 100 51")
enc_fresh = encode_board(fresh)
OUT["history_blindness"] = {
    "fresh_fen": fresh.fen(),
    "repeated_fen": repeated.fen(),
    "repeated_can_claim_threefold": repeated.can_claim_threefold_repetition(),
    "repeated_is_repetition_3": repeated.is_repetition(3),
    "repeated_halfmove_clock": repeated.halfmove_clock,
    "halfmove100_can_claim_fifty": halfmove100.can_claim_fifty_moves(),
    "encoding_equal_fresh_vs_repeated": bool(np.array_equal(enc_fresh, encode_board(repeated))),
    "encoding_equal_fresh_vs_halfmove100": bool(np.array_equal(enc_fresh, encode_board(halfmove100))),
    "raw_value_fresh": raw_value(fresh),
    "raw_value_repeated": raw_value(repeated),
    "raw_value_halfmove100": raw_value(halfmove100),
    "terminal_value_repeated_stm": terminal_value_for_side_to_move(repeated),
    "terminal_value_fresh_stm": terminal_value_for_side_to_move(fresh),
}

# ---- 5. Root noise in actual self-play conditions --------------------------
noise_stats = []
rc8 = root_board.parse_san("Rc8+")
for seed in range(20):
    np.random.seed(1000 + seed)
    probs, root = MCTS(model, "cpu", simulations=32, c_puct=1.5,
                       dirichlet_alpha=0.3, dirichlet_epsilon=0.20).run(
        root_board, add_root_noise=True, temperature=0.05)
    child = root.children[rc8]
    rook_visits = sum(c.visit_count for m, c in root.children.items()
                      if root_board.piece_at(m.from_square).piece_type == chess.ROOK)
    top = max(root.children.items(), key=lambda kv: kv[1].visit_count)[0]
    noise_stats.append({
        "seed": 1000 + seed,
        "rc8_prior_after_noise": round(child.prior, 4),
        "rc8_visits": child.visit_count,
        "rook_visits_total": rook_visits,
        "top_move": root_board.san(top),
    })
OUT["root_noise_20seeds_sims32"] = {
    "rc8_prior_mean": round(float(np.mean([r["rc8_prior_after_noise"] for r in noise_stats])), 4),
    "rc8_prior_min": min(r["rc8_prior_after_noise"] for r in noise_stats),
    "rc8_prior_max": max(r["rc8_prior_after_noise"] for r in noise_stats),
    "rc8_visited_seeds": sum(1 for r in noise_stats if r["rc8_visits"] > 0),
    "rc8_visits_total": sum(r["rc8_visits"] for r in noise_stats),
    "rook_visits_mean": round(float(np.mean([r["rook_visits_total"] for r in noise_stats])), 2),
    "top_move_counts": dict(collections.Counter(r["top_move"] for r in noise_stats)),
    "rows": noise_stats,
}

print(json.dumps(OUT, indent=2, ensure_ascii=False))
with open("/home/hatch/workspace/muse-chess-omega/experiments/d10c_audit.json", "w") as f:
    json.dump(OUT, f, indent=2, ensure_ascii=False)
