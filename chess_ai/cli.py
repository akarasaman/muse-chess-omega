import argparse, json, random, yaml, torch
from pathlib import Path
import numpy as np
from chess_ai.model.network import PolicyValueNet
from chess_ai.model.checkpoint import save_checkpoint, load_checkpoint
from chess_ai.training.replay_buffer import ReplayBuffer
from chess_ai.training.selfplay import play_self_game
from chess_ai.training.trainer import train_steps
from chess_ai.evaluation.tournament import evaluate_candidate

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="config.yaml")
    ap.add_argument("--iterations", type=int, default=1)
    args = ap.parse_args()
    cfg = yaml.safe_load(open(args.config, encoding="utf-8"))
    random.seed(cfg["seed"]); np.random.seed(cfg["seed"]); torch.manual_seed(cfg["seed"])
    device = "cuda" if cfg.get("device", "auto") == "auto" and torch.cuda.is_available() else (
        "cpu" if cfg.get("device", "auto") == "auto" else cfg["device"])
    model_cfg = cfg["model"]
    incumbent = PolicyValueNet(**model_cfg).to(device)
    candidate = PolicyValueNet(**model_cfg).to(device)
    opt = torch.optim.AdamW(candidate.parameters(), lr=cfg["training"]["learning_rate"],
                            weight_decay=cfg["training"]["weight_decay"])
    replay = ReplayBuffer(cfg["training"]["replay_capacity"])
    replay.load(cfg["paths"]["replay_file"])
    ckpt_dir = Path(cfg["paths"]["checkpoint_dir"]); ckpt_dir.mkdir(parents=True, exist_ok=True)
    run_dir = Path(cfg["paths"]["run_dir"]); run_dir.mkdir(parents=True, exist_ok=True)
    incumbent_path = ckpt_dir / "incumbent.pt"
    if incumbent_path.exists():
        load_checkpoint(incumbent_path, incumbent, map_location=device)
    else:
        save_checkpoint(incumbent_path, incumbent, iteration=0, config=cfg)
    for iteration in range(1, args.iterations + 1):
        candidate.load_state_dict(incumbent.state_dict())
        candidate.train()
        game_lengths = []
        for _ in range(cfg["selfplay"]["games_per_iteration"]):
            samples, board = play_self_game(
                candidate, device,
                simulations=cfg["search"]["simulations"],
                c_puct=cfg["search"]["c_puct"],
                max_plies=cfg["selfplay"]["max_plies"],
                temperature_moves=cfg["search"]["temperature_moves"],
                dirichlet_alpha=cfg["search"]["dirichlet_alpha"],
                dirichlet_epsilon=cfg["search"]["dirichlet_epsilon"])
            replay.add_game(samples); game_lengths.append(len(samples))
        replay.save(cfg["paths"]["replay_file"])
        train_metrics = train_steps(candidate, opt, replay, device,
                                    cfg["training"]["batch_size"],
                                    cfg["training"]["updates_per_iteration"])
        candidate.eval(); incumbent.eval()
        score, scores = evaluate_candidate(candidate, incumbent, device,
                                           cfg["evaluation"]["games"],
                                           cfg["evaluation"]["simulations"])
        promoted = score >= cfg["evaluation"]["promotion_threshold"]
        if promoted:
            incumbent.load_state_dict(candidate.state_dict())
            save_checkpoint(incumbent_path, incumbent, iteration=iteration, config=cfg)
        save_checkpoint(ckpt_dir / f"candidate_{iteration:04d}.pt",
                        candidate, iteration=iteration, config=cfg)
        record = {"iteration": iteration, "device": device, "replay_size": len(replay),
                  "mean_game_plies": float(np.mean(game_lengths)) if game_lengths else 0,
                  "train": train_metrics, "candidate_score": score,
                  "evaluation_scores": scores, "promoted": promoted}
        with open(run_dir / "metrics.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")
        print(json.dumps(record, indent=2))
    replay.save(cfg["paths"]["replay_file"])

if __name__ == "__main__":
    main()
