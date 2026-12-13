import torch
from chess_ai.training.loss import policy_value_loss

def train_steps(model, optimizer, replay, device, batch_size=64, updates=100):
    if len(replay) < 2:
        return {"loss": None, "policy_loss": None, "value_loss": None}
    model.train()
    totals = [0.0, 0.0, 0.0]
    steps = 0
    for _ in range(updates):
        states, policies, values = replay.sample(batch_size)
        x = torch.from_numpy(states).to(device)
        p = torch.from_numpy(policies).to(device)
        v = torch.from_numpy(values).to(device)
        optimizer.zero_grad(set_to_none=True)
        logits, pred_values = model(x)
        loss, pl, vl = policy_value_loss(logits, pred_values, p, v)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 5.0)
        optimizer.step()
        totals[0] += float(loss.item())
        totals[1] += float(pl.item())
        totals[2] += float(vl.item())
        steps += 1
    model.eval()
    return {k: v / max(steps, 1) for k, v in zip(
        ["loss", "policy_loss", "value_loss"], totals
    )}
