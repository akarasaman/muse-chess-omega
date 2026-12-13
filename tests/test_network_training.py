import chess
import numpy as np
import pytest

torch = pytest.importorskip("torch")

from chess_ai.environment.action_space import ACTION_SIZE, encode_move
from chess_ai.environment.encoding import encode_board
from chess_ai.model.checkpoint import load_checkpoint, save_checkpoint
from chess_ai.model.network import PolicyValueNet
from chess_ai.training.replay_buffer import ReplayBuffer
from chess_ai.training.trainer import train_steps


def test_forward_train_and_checkpoint_roundtrip(tmp_path):
    torch.manual_seed(17)
    np.random.seed(17)
    model = PolicyValueNet(channels=8, residual_blocks=1)
    optimizer = torch.optim.AdamW(model.parameters(), lr=3e-4)

    board = chess.Board()
    x = torch.from_numpy(encode_board(board)).unsqueeze(0)
    model.eval()
    with torch.no_grad():
        logits, value = model(x)
    assert logits.shape == (1, ACTION_SIZE)
    assert value.shape == (1,)

    replay = ReplayBuffer(capacity=100)
    samples = []
    for _ in range(8):
        move = next(iter(board.legal_moves))
        samples.append((encode_board(board), [(encode_move(move), 1.0)], 0.0))
        board.push(move)
    replay.add_game(samples)
    result = train_steps(model, optimizer, replay, "cpu", batch_size=4, updates=2)
    assert result["loss"] is not None and np.isfinite(result["loss"])

    path = tmp_path / "ckpt.pt"
    save_checkpoint(path, model, optimizer, iteration=1, config={"channels": 8})
    restored = PolicyValueNet(channels=8, residual_blocks=1)
    payload = load_checkpoint(path, restored)
    assert payload["iteration"] == 1
    model.eval()
    restored.eval()
    with torch.no_grad():
        assert torch.equal(model(x)[0], restored(x)[0])
        assert torch.equal(model(x)[1], restored(x)[1])
