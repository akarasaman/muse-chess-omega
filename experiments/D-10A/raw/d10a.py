import sys, random, numpy as np, torch, chess, json, collections
sys.path.insert(0,"/home/hatch/workspace/muse-chess-omega")
from chess_ai.model.network import PolicyValueNet
from chess_ai.model.checkpoint import load_checkpoint
from chess_ai.training.selfplay import play_self_game
m=PolicyValueNet(channels=64,residual_blocks=4)
load_checkpoint("/home/hatch/workspace/muse-chess-omega/models/checkpoints/candidate_0001.pt",m,map_location="cpu"); m.eval()
groups=[
 ("Q_white","8/8/8/4k3/8/3K4/8/3Q4 w - - 0 1"),("Q_black","3q4/8/3k4/8/4K3/8/8/8 b - - 0 1"),
 ("R_white","8/8/8/4k3/8/3K4/8/3R4 w - - 0 1"),("R_black","3r4/8/3k4/8/4K3/8/8/8 b - - 0 1"),
 ("QR_white","8/8/8/4k3/8/3K4/8/3Q3r w - - 0 1"),("QR_black","3q3R/8/3k4/8/4K3/8/8/8 b - - 0 1"),
]
for i,(name,fen) in enumerate(groups):
    for seed in [1,2]:
        random.seed(900+i*10+seed); np.random.seed(900+i*10+seed); torch.manual_seed(900+i*10+seed)
        samples,board=play_self_game(m,"cpu",simulations=32,max_plies=80,temperature_moves=4,start_fen=fen,exclude_truncated=True)
        outcome=board.outcome(claim_draw=True)
        labels=collections.Counter(round(float(x[2]),0) for x in samples)
        print(json.dumps({"group":name,"seed":seed,"result":board.result(claim_draw=True) if outcome else "truncated",
          "termination":str(outcome.termination) if outcome else None,"plies":len(board.move_stack),
          "samples":len(samples),"labels":{str(k):v for k,v in labels.items()}}),flush=True)
