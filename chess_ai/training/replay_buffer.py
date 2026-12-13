from collections import deque
import numpy as np
from chess_ai.environment.action_space import ACTION_SIZE

class ReplayBuffer:
    def __init__(self, capacity=50000):
        self.data = deque(maxlen=int(capacity))

    def add_game(self, samples):
        self.data.extend(samples)

    def __len__(self):
        return len(self.data)

    def sample(self, batch_size):
        idx = np.random.choice(len(self.data), size=min(batch_size, len(self.data)), replace=False)
        batch = [self.data[int(i)] for i in idx]
        states = np.stack([x[0] for x in batch]).astype(np.float32)
        # Dense targets are created only for this mini-batch. Stored replay remains sparse.
        policies = np.zeros((len(batch), ACTION_SIZE), dtype=np.float32)
        for row, sample in enumerate(batch):
            for action, probability in sample[1]:
                policies[row, int(action)] = float(probability)
        values = np.asarray([x[2] for x in batch], dtype=np.float32)
        return states, policies, values

    def save(self, path):
        import pickle
        from pathlib import Path
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, "wb") as f:
            pickle.dump(list(self.data), f, protocol=pickle.HIGHEST_PROTOCOL)

    def load(self, path):
        import pickle, os
        if os.path.exists(path):
            with open(path, "rb") as f:
                self.data.extend(pickle.load(f))
