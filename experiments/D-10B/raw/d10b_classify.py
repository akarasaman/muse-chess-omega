import sys, random, json, collections
import numpy as np, torch, chess
torch.set_num_threads(1)
sys.path.insert(0, "/home/hatch/workspace/muse-chess-omega")
from chess_ai.model.network import PolicyValueNet
from chess_ai.model.checkpoint import load_checkpoint
from chess_ai.search.mcts import MCTS

GROUPS = [
    ("Q_white", "8/8/8/4k3/8/3K4/8/3Q4 w - - 0 1", chess.WHITE),
    ("Q_black", "3q4/8/3k4/8/4K3/8/8/8 b - - 0 1", chess.BLACK),
    ("R_white", "8/8/8/4k3/8/3K4/8/3R4 w - - 0 1", chess.WHITE),
    ("R_black", "3r4/8/3k4/8/4K3/8/8/8 b - - 0 1", chess.BLACK),
    ("QR_white", "8/8/8/4k3/8/3K4/8/3Q3r w - - 0 1", chess.WHITE),
    ("QR_black", "3q3R/8/3k4/8/4K3/8/8/8 b - - 0 1", chess.BLACK),
]
EXPECTED = {  # from D-10A logs: (plies, termination)
    ("Q_white",1):(80,"truncated"),("Q_white",2):(16,"INSUFFICIENT_MATERIAL"),
    ("Q_black",1):(31,"THREEFOLD_REPETITION"),("Q_black",2):(28,"THREEFOLD_REPETITION"),
    ("R_white",1):(38,"THREEFOLD_REPETITION"),("R_white",2):(14,"THREEFOLD_REPETITION"),
    ("R_black",1):(51,"THREEFOLD_REPETITION"),("R_black",2):(33,"THREEFOLD_REPETITION"),
    ("QR_white",1):(39,"THREEFOLD_REPETITION"),("QR_white",2):(54,"THREEFOLD_REPETITION"),
    ("QR_black",1):(37,"THREEFOLD_REPETITION"),("QR_black",2):(51,"THREEFOLD_REPETITION"),
}

def pos_key(board):
    return " ".join(board.fen().split()[:4])

def play(m, name, fen, adv, seed):
    board = chess.Board(fen)
    moves = []          # dict per ply
    keys = [pos_key(board)]
    for ply in range(80):
        if board.is_game_over(claim_draw=True):
            break
        search = MCTS(m, "cpu", 32, 1.5, 0.3, 0.20)
        temp = 1.0 if ply < 4 else 0.05
        probs, root = search.run(board, add_root_noise=True, temperature=temp)
        # record root stats (no RNG consumed)
        children = []
        for mv, ch in root.children.items():
            piece = board.piece_at(mv.from_square)
            b2 = board.copy(stack=False); san = b2.san(mv); b2.push(mv)
            children.append({
                "uci": mv.uci(), "san": san,
                "piece": piece.symbol() if piece else "?",
                "prior": round(float(ch.prior), 4),
                "visits": int(ch.visit_count),
                "q_root": round(float(-ch.value), 4) if ch.visit_count else None,
                "check": bool(b2.is_check()),
                "capture": bool(board.is_capture(mv)),
            })
        ms = list(probs.keys()); p = np.array(list(probs.values()), dtype=np.float64); p = p / p.sum()
        chosen = ms[int(np.random.choice(len(ms), p=p))]
        piece = board.piece_at(chosen.from_square)
        san = board.san(chosen)
        board.push(chosen)
        moves.append({
            "ply": ply, "side": "w" if piece.color == chess.WHITE else "b",
            "adv_side": bool(piece.color == adv),
            "san": san, "uci": chosen.uci(), "piece": piece.symbol(),
            "check": bool(board.is_check()),
            "fen_after": board.fen(),
            "children": children,
        })
        keys.append(pos_key(board))
    outcome = board.outcome(claim_draw=True)
    term = outcome.termination.name if outcome else "truncated"
    return board, moves, keys, term

def classify(name, seed, adv, board, moves, keys, term):
    exp_plies, exp_term = EXPECTED[(name, seed)]
    rec = {"group": name, "seed": seed, "plies": len(moves), "termination": term,
           "expected_plies": exp_plies, "expected_termination": exp_term,
           "reproduced": len(moves) == exp_plies and term == exp_term,
           "moves_san": [m["san"] for m in moves],
           "adv_color": "w" if adv == chess.WHITE else "b"}
    if term != "THREEFOLD_REPETITION":
        return rec
    # claim_draw=True also stops when a legal move WOULD create the third
    # occurrence (anticipatory claim), so the final position itself may have
    # occurred only once or twice. Find the actual repetition target.
    counts = collections.Counter(keys)
    claim_moves = []
    for mv in board.legal_moves:
        board.push(mv); k = pos_key(board); board.pop()
        if counts[k] >= 2:
            claim_moves.append((mv, k))
    if counts[keys[-1]] >= 3:
        target_key, claim_type = keys[-1], "actual_third_occurrence"
    elif claim_moves:
        target_key, claim_type = claim_moves[0][1], "anticipatory_claim_move"
    else:
        target_key, claim_type = keys[-1], "unresolved"
    occ = [i for i, k in enumerate(keys) if k == target_key]
    rec["final_position_fen"] = board.fen()
    rec["final_position_occurrences"] = counts[keys[-1]]
    rec["claim_type"] = claim_type
    rec["claim_moves_san"] = [board.san(mv) for mv, _ in claim_moves]
    rec["target_occurrences_at_ply"] = occ
    rec["occurrences_at_ply"] = occ
    # final cycle: moves between the target's last two occurrences
    for label, (a, b) in {"final_cycle": (occ[-2], occ[-1]),
                          "full_segment": (occ[0], occ[-1])}.items():
        seg = moves[a:b]
        piece_counts = collections.Counter(
            ("adv" if m["adv_side"] else "def") + ":" + m["piece"].upper() for m in seg)
        rec[label] = {
            "plies": len(seg),
            "moves": [m["san"] for m in seg],
            "piece_move_counts": dict(piece_counts),
            "checks": sum(1 for m in seg if m["check"]),
            "adv_major_moves": sum(1 for m in seg if m["adv_side"] and m["piece"].upper() in "QR"),
            "adv_king_moves": sum(1 for m in seg if m["adv_side"] and m["piece"].upper() == "K"),
            "def_king_moves": sum(1 for m in seg if not m["adv_side"] and m["piece"].upper() == "K"),
            "def_major_moves": sum(1 for m in seg if not m["adv_side"] and m["piece"].upper() in "QR"),
        }
    # root stats on advantage-side plies inside final cycle
    a, b = occ[-2], occ[-1]
    adv_plies = []
    for m in moves[a:b]:
        if not m["adv_side"]:
            continue
        ch = m["children"]
        checks = [c for c in ch if c["check"]]
        king = [c for c in ch if c["piece"].upper() == "K"]
        major = [c for c in ch if c["piece"].upper() in "QR"]
        adv_plies.append({
            "ply": m["ply"], "chosen": m["san"], "chosen_piece": m["piece"].upper(),
            "legal": len(ch),
            "king_prior_mass": round(sum(c["prior"] for c in king), 4),
            "major_prior_mass": round(sum(c["prior"] for c in major), 4),
            "king_visits": sum(c["visits"] for c in king),
            "major_visits": sum(c["visits"] for c in major),
            "check_moves": [{"san": c["san"], "prior": c["prior"], "visits": c["visits"],
                             "q_root": c["q_root"]} for c in sorted(checks, key=lambda c: -c["prior"])],
            "top_prior": max(ch, key=lambda c: c["prior"])["san"],
            "top_visits": max(ch, key=lambda c: c["visits"])["san"],
        })
    rec["final_cycle_adv_root_stats"] = adv_plies
    # whole-game advantage behaviour
    rec["adv_major_moves_total"] = sum(1 for m in moves if m["adv_side"] and m["piece"].upper() in "QR")
    rec["adv_checks_total"] = sum(1 for m in moves if m["adv_side"] and m["check"])
    rec["adv_plies_total"] = sum(1 for m in moves if m["adv_side"])
    # material at end (advantage retained?)
    vals = {chess.QUEEN: 9, chess.ROOK: 5}
    mat = {True: 0, False: 0}
    for sq, pc in board.piece_map().items():
        mat[pc.color == adv] += vals.get(pc.piece_type, 0)
    rec["final_material_adv_minus_def"] = mat[True] - mat[False]
    return rec

def main():
    i = int(sys.argv[1]); name, fen, adv = GROUPS[i]
    m = PolicyValueNet(channels=64, residual_blocks=4)
    load_checkpoint("/home/hatch/workspace/muse-chess-omega/models/checkpoints/candidate_0001.pt", m, map_location="cpu")
    m.eval()
    for seed in [1, 2]:
        s = 900 + i * 10 + seed
        random.seed(s); np.random.seed(s); torch.manual_seed(s)
        board, moves, keys, term = play(m, name, fen, adv, seed)
        rec = classify(name, seed, adv, board, moves, keys, term)
        print(json.dumps(rec), flush=True)

if __name__ == "__main__":
    main()
