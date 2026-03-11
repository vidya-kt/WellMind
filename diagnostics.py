# diagnostics.py (final version)
import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import log_loss

MODEL_PATH = "models/lgbm_calibrated.pkl"
SCALER_PATH = "models/scaler_combined.pkl"
LE_PATH = "models/label_encoder_combined.pkl"
DATA_PATH = "data/combined_data_new1.csv"

# Load artifacts
model = joblib.load(MODEL_PATH)
scaler = joblib.load(SCALER_PATH)
le = joblib.load(LE_PATH)

# Load dataset
df = pd.read_csv(DATA_PATH)

# 🔥 FIX: Normalize labels to lowercase so they match the trained encoder
df["target_label"] = (
    df["target_label"]
    .astype(str)
    .str.strip()
    .str.lower()
)

# Social engagement numeric mapping
df["social_engagement"] = df["social_engagement"].map({
    "Low": 0, "Medium": 1, "High": 2
})

df = df.dropna()

X = df[[
    "depression_score", "anxiety_score", "stress_score",
    "sleep_quality", "exercise_freq", "screen_time",
    "social_engagement", "age"
]]

y = df["target_label"]

# 🔥 FIX: Check LabelEncoder consistency
missing = set(y.unique()) - set(le.classes_)
if missing:
    raise ValueError(
        f"❌ Dataset contains labels not present in the trained model: {missing}\n"
        f"✔ You must clean dataset BEFORE training or diagnostics."
    )

# Encode labels
y_enc = le.transform(y)

# Scale
X_s = scaler.transform(X)

# Predict probabilities
y_prob = model.predict_proba(X_s)

# Normalize probabilities
y_prob = y_prob / (y_prob.sum(axis=1, keepdims=True) + 1e-12)

# Metrics
ll = log_loss(y_enc, y_prob)
y_onehot = np.eye(y_prob.shape[1])[y_enc]
brier = np.mean(np.sum((y_prob - y_onehot)**2, axis=1))
entropy = -np.sum(y_prob * np.log(y_prob + 1e-12), axis=1)

print("Log loss:", ll)
print("Brier score:", brier)
print("Avg entropy:", float(np.mean(entropy)))
print("Max entropy:", float(np.max(entropy)))
print("Theoretical max entropy:", float(np.log(y_prob.shape[1])))
