"""
Attention-BiLSTM Model Architecture
===================================
Spatiotemporal Deep Learning model with learned Attention & Gaussian NLL Uncertainty.

Pipeline:
  Input (batch, timesteps=7, features)
        ↓
   1D CNN (spatial/local feature extraction)
        ↓
  Bidirectional LSTM (temporal dependencies)
        ↓
  Temporal Attention (learned sequence weighting)
        ↓
  Gaussian Output: Predicts Mean μ (PM2.5) & Log-Variance log(σ²) (Predictive Uncertainty)
"""
from __future__ import annotations

import logging
import math
from typing import Tuple, Dict, Any, Optional
import numpy as np

logger = logging.getLogger(__name__)

try:
    import torch
    import torch.nn as nn
    import torch.nn.functional as F
    import torch.optim as optim
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False
    logger.warning("PyTorch not found. AttentionBiLSTM PyTorch model will be disabled until installed.")


if TORCH_AVAILABLE:

    class TemporalAttention(nn.Module):
        """Learned Bahdanau-style temporal attention over BiLSTM hidden states."""
        def __init__(self, hidden_dim: int):
            super().__init__()
            self.weight_proj = nn.Linear(hidden_dim, hidden_dim)
            self.v_proj = nn.Linear(hidden_dim, 1, bias=False)

        def forward(self, lstm_outputs: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
            # lstm_outputs: (batch, seq_len, hidden_dim)
            u = torch.tanh(self.weight_proj(lstm_outputs))  # (batch, seq_len, hidden_dim)
            scores = self.v_proj(u).squeeze(-1)            # (batch, seq_len)
            weights = F.softmax(scores, dim=-1)           # (batch, seq_len)
            context = torch.bmm(weights.unsqueeze(1), lstm_outputs).squeeze(1)  # (batch, hidden_dim)
            return context, weights


    class AttentionBiLSTMModule(nn.Module):
        """
        CNN + BiLSTM + Attention PyTorch Module for PM2.5 prediction & Gaussian NLL.
        """
        def __init__(self, in_features: int, cnn_out: int = 32, lstm_hidden: int = 64):
            super().__init__()
            # 1D Convolution over input features: input shape (batch, in_features, seq_len)
            self.conv1 = nn.Conv1d(in_channels=in_features, out_channels=cnn_out, kernel_size=3, padding=1)
            self.conv2 = nn.Conv1d(in_channels=cnn_out, out_channels=cnn_out, kernel_size=3, padding=1)
            
            # BiLSTM layer
            self.bilstm = nn.LSTM(
                input_size=cnn_out,
                hidden_size=lstm_hidden,
                num_layers=1,
                batch_first=True,
                bidirectional=True
            )
            
            # Attention layer (hidden_dim = lstm_hidden * 2 for bidirectional)
            self.attention = TemporalAttention(hidden_dim=lstm_hidden * 2)
            
            # Head 1: Mean PM2.5 prediction μ
            self.fc_mean = nn.Sequential(
                nn.Linear(lstm_hidden * 2, 32),
                nn.ReLU(),
                nn.Linear(32, 1)
            )
            
            # Head 2: Log-variance prediction log(σ²) for Gaussian NLL uncertainty
            self.fc_logvar = nn.Sequential(
                nn.Linear(lstm_hidden * 2, 32),
                nn.ReLU(),
                nn.Linear(32, 1)
            )

        def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
            # x shape: (batch, seq_len, in_features)
            # Permute for Conv1D: (batch, in_features, seq_len)
            x_conv = x.permute(0, 2, 1)
            feat = F.relu(self.conv1(x_conv))
            feat = F.relu(self.conv2(feat))
            
            # Permute back for LSTM: (batch, seq_len, cnn_out)
            feat_lstm = feat.permute(0, 2, 1)
            lstm_out, _ = self.bilstm(feat_lstm)  # (batch, seq_len, lstm_hidden*2)
            
            # Apply attention
            context, attn_weights = self.attention(lstm_out)
            
            # Predict mean and log-variance
            mean = self.fc_mean(context).squeeze(-1)
            logvar = self.fc_logvar(context).squeeze(-1)
            
            return mean, logvar, attn_weights


def gaussian_nll_loss(mean: torch.Tensor, logvar: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
    """Gaussian Negative Log-Likelihood Loss."""
    precision = torch.exp(-logvar)
    loss = 0.5 * (logvar + precision * (target - mean) ** 2)
    return torch.mean(loss)


class AttentionBiLSTMModel:
    """
    Wrapper class for Attention-BiLSTM model training, serialization, and inference.
    """
    def __init__(self, in_features: int):
        self.in_features = in_features
        self.device = "cuda" if TORCH_AVAILABLE and torch.cuda.is_available() else "cpu"
        self.module = AttentionBiLSTMModule(in_features=in_features) if TORCH_AVAILABLE else None

    def fit(
        self,
        X_train: np.ndarray,
        y_train: np.ndarray,
        X_val: np.ndarray,
        y_val: np.ndarray,
        epochs: int = 40,
        batch_size: int = 32,
        lr: float = 0.001
    ) -> Dict[str, Any]:
        """Train Attention-BiLSTM with Gaussian NLL loss."""
        if not TORCH_AVAILABLE or self.module is None:
            raise RuntimeError("PyTorch is required for AttentionBiLSTM model training.")

        self.module.to(self.device)
        optimizer = optim.Adam(self.module.parameters(), lr=lr)

        X_t = torch.tensor(X_train, dtype=torch.float32, device=self.device)
        y_t = torch.tensor(y_train, dtype=torch.float32, device=self.device)
        X_v = torch.tensor(X_val, dtype=torch.float32, device=self.device)
        y_v = torch.tensor(y_val, dtype=torch.float32, device=self.device)

        dataset = torch.utils.data.TensorDataset(X_t, y_t)
        loader = torch.utils.data.DataLoader(dataset, batch_size=batch_size, shuffle=True)

        best_val_loss = float("inf")
        best_weights = None

        for epoch in range(epochs):
            self.module.train()
            for bx, by in loader:
                optimizer.zero_grad()
                mean, logvar, _ = self.module(bx)
                loss = gaussian_nll_loss(mean, logvar, by)
                loss.backward()
                optimizer.step()

            # Validation
            self.module.eval()
            with torch.no_grad():
                val_mean, val_logvar, _ = self.module(X_v)
                val_loss = gaussian_nll_loss(val_mean, val_logvar, y_v).item()

            if val_loss < best_val_loss:
                best_val_loss = val_loss
                best_weights = {k: v.cpu().clone() for k, v in self.module.state_dict().items()}

        if best_weights:
            self.module.load_state_dict(best_weights)

        # Compute predictions on validation set
        self.module.eval()
        with torch.no_grad():
            preds, logvars, attns = self.module(X_v)
            preds_np = preds.cpu().numpy()
            vars_np = np.exp(logvars.cpu().numpy())

        return {
            "predictions": preds_np,
            "uncertainty": np.sqrt(vars_np),
            "val_loss": best_val_loss,
        }

    def predict(self, X: np.ndarray) -> Tuple[np.ndarray, np.ndarray, List[str]]:
        """
        Run inference: Returns (mean_predictions, uncertainty_std, confidence_labels).
        """
        if not TORCH_AVAILABLE or self.module is None:
            raise RuntimeError("PyTorch is required for AttentionBiLSTM inference.")

        self.module.eval()
        self.module.to(self.device)
        X_t = torch.tensor(X, dtype=torch.float32, device=self.device)

        with torch.no_grad():
            mean, logvar, _ = self.module(X_t)
            preds = mean.cpu().numpy()
            std = np.sqrt(np.exp(logvar.cpu().numpy()))

        confidence = []
        for s in std:
            if s < 10.0:
                confidence.append("High")
            elif s < 25.0:
                confidence.append("Moderate")
            else:
                confidence.append("Low")

        return preds, std, confidence

    def save(self, filepath: str):
        """Save PyTorch module weights."""
        if TORCH_AVAILABLE and self.module:
            torch.save(self.module.state_dict(), filepath)

    def load(self, filepath: str):
        """Load PyTorch module weights."""
        if TORCH_AVAILABLE and self.module:
            self.module.load_state_dict(torch.load(filepath, map_location=self.device))
