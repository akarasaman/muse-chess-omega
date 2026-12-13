# MUSE CHESS OMEGA

A small, research-oriented chess self-play project. The first milestone is a working local training loop:
1. Generate self-play games
2. Store positions, MCTS visit distributions, and game outcomes
3. Train a policy/value network
4. Compare candidate and incumbent models
5. Keep the candidate only when it performs better

Muse is intentionally an optional analysis layer. The chess learner works without a Muse API key.

## Current scope

- Python training environment: `python-chess` + PyTorch
- AlphaZero-inspired policy/value network and PUCT MCTS
- Self-play and replay buffer
- Candidate-vs-incumbent evaluation
- Simple browser chessboard for legal human moves (AI-in-browser export is a later milestone)

This is an experimental starter, not a competitive chess engine. Small Colab runs are for verifying the pipeline, not proving playing strength.

## Google Colab quick start

1. Upload this repository ZIP to Google Drive, or clone your GitHub repository.
2. Open `notebooks/00_colab_quickstart.ipynb` in Colab.
3. Run the cells from top to bottom.
4. Start with the small settings in `config.yaml`.
5. Review `runs/metrics.jsonl` and the saved checkpoints.

For a GitHub clone, replace the setup cell's `PROJECT_SOURCE` with your repository URL.

## Local setup

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m chess_ai.cli --config config.yaml --iterations 2
```

## Important design choices

- All chess legality, repetition, castling, en passant, and promotion rules are delegated to `python-chess`.
- Actions use a fixed 20,480-entry encoding: from-square × to-square × promotion-kind.
- The observation has 18 planes and is always encoded from the absolute board colors; the side-to-move plane and legal-action mask provide turn context.
- The value target is from the perspective of the player to move at the stored position.
- Model selection uses paired colors and a fixed evaluation budget. Tiny samples are noisy; increase games before drawing conclusions.
- Keep `runs/`, large checkpoints, and replay files out of Git.

## Milestones

- V0.1: browser board and rules
- V0.2: Python game environment and legal action encoding
- V0.3: self-play and replay storage
- V0.4: policy/value training and candidate evaluation
- Later: ONNX export, browser inference, Muse analysis adapter, human PGN import

## License

Choose and add a license before publishing or redistributing.
