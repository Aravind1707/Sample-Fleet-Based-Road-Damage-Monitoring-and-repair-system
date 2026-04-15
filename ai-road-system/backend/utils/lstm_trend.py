import torch
import torch.nn as nn
from typing import List


class LSTMModel(nn.Module):
    def __init__(self, input_size: int = 1, hidden_size: int = 32, num_layers: int = 2):
        super().__init__()
        self.lstm = nn.LSTM(input_size, hidden_size, num_layers, batch_first=True)
        self.fc = nn.Linear(hidden_size, 1)

    def forward(self, x):
        out, _ = self.lstm(x)
        return self.fc(out[:, -1, :])


def predict_next(scores: List[float], window: int = 5) -> float:
    if len(scores) < window:
        return scores[-1] if scores else 0.0

    data = scores[-window:]
    min_v, max_v = min(data), max(data)
    rng = max_v - min_v if max_v != min_v else 1.0
    normalized = [(v - min_v) / rng for v in data]

    model = LSTMModel()
    x = torch.tensor(normalized, dtype=torch.float32).unsqueeze(0).unsqueeze(-1)

    with torch.no_grad():
        out = model(x).item()

    return max(0, out * rng + min_v)
