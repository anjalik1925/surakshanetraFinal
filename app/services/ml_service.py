import torch
import os

from app.ml.model import HybridLSTM_SNN
from app.ml.preprocess import preprocess_sequence

device = torch.device("cpu")

# ✅ get backend/app path correctly
BASE_DIR = os.path.dirname(os.path.dirname(__file__))  # app/
MODEL_PATH = os.path.join(BASE_DIR, "ml", "surakshanetra_model_final.pth")


class MLService:
    def __init__(self):
        self.model = HybridLSTM_SNN().to(device)

        print("MODEL PATH:", MODEL_PATH)  # 👈 debug

        self.model.load_state_dict(
            torch.load(MODEL_PATH, map_location=device)
        )

        self.model.eval()

    def classify(self, prob):
        if prob > 0.8:
            return "Risky"
        elif prob < 0.2:
            return "Normal"
        return "Ambiguous"

    def predict(self, skeleton):
        features = preprocess_sequence(skeleton)

        tensor = torch.tensor(features, dtype=torch.float32).unsqueeze(0)

        with torch.no_grad():
            output = self.model(tensor)
            prob = torch.sigmoid(output).item()

        return {
            "risk_score": prob,
            "label": self.classify(prob),
        }


ml_service = MLService()