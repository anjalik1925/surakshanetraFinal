import torch
import torch.nn as nn
import snntorch as snn


class HybridLSTM_SNN(nn.Module):
    def __init__(self):
        super().__init__()

        self.lstm = nn.LSTM(
            input_size=150,
            hidden_size=128,
            batch_first=True
        )

        self.fc1 = nn.Linear(128, 64)
        self.fc2 = nn.Linear(64, 32)

        self.relu = nn.ReLU()
        self.lif = snn.Leaky(beta=0.9)

        self.out = nn.Linear(32, 1)

    def forward(self, x):
        lstm_out, _ = self.lstm(x)

        x = lstm_out[:, -1, :]

        x = self.relu(self.fc1(x))
        x = self.relu(self.fc2(x))

        mem = self.lif.init_leaky()
        spk, mem = self.lif(x, mem)

        out = self.out(spk)

        return out