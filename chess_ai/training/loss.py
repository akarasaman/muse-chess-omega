import torch
import torch.nn.functional as F

def policy_value_loss(policy_logits, values, target_policies, target_values):
    policy_loss = -(target_policies * F.log_softmax(policy_logits, dim=1)).sum(dim=1).mean()
    value_loss = F.mse_loss(values, target_values)
    return policy_loss + value_loss, policy_loss.detach(), value_loss.detach()
