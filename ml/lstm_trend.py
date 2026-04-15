"""LSTM-based damage trend prediction with numpy fallback."""
import numpy as np
import logging

logger = logging.getLogger(__name__)

class LSTMTrend:
    def __init__(self, input_size: int = 1, hidden_size: int = 32, num_layers: int = 1):
        self.input_size = input_size
        self.hidden_size = hidden_size
        self.num_layers = num_layers
        self.model = None
        self._torch_available = False
        try:
            import torch
            self._torch_available = True
        except ImportError:
            logger.warning("torch not available; using linear regression fallback")

    def train(self, data: list):
        if self._torch_available:
            self._train_torch(data)
        else:
            self._train_numpy(data)

    def predict(self, sequence: list) -> float:
        if self._torch_available and self.model is not None:
            return self._predict_torch(sequence)
        return self._predict_numpy(sequence)

    def _train_numpy(self, data: list):
        self._data = np.array(data, dtype=float)

    def _predict_numpy(self, sequence: list) -> float:
        arr = np.array(sequence, dtype=float)
        n = len(arr)
        if n < 2:
            return float(arr[-1]) if n > 0 else 0.0
        x = np.arange(n)
        slope = np.polyfit(x, arr, 1)[0]
        return float(arr[-1] + slope)

    def _train_torch(self, data: list):
        import torch
        import torch.nn as nn
        arr = torch.tensor(data, dtype=torch.float32).unsqueeze(-1).unsqueeze(0)
        self.model = nn.LSTM(self.input_size, self.hidden_size, self.num_layers, batch_first=True)

    def _predict_torch(self, sequence: list) -> float:
        import torch
        arr = torch.tensor(sequence, dtype=torch.float32).unsqueeze(-1).unsqueeze(0)
        with torch.no_grad():
            out, _ = self.model(arr)
        return float(out[0, -1, 0])
