import joblib
import pandas as pd
from sklearn.metrics import accuracy_score

# Load saved model artifacts
model = joblib.load("models/lgbm_calibrated.pkl")   # final calibrated model
scaler = joblib.load("models/scaler_combined.pkl")
le = joblib.load("models/label_encoder_combined.pkl")

# Load dataset
df = pd.read_csv("data/combined_data_new1.csv")

# Same preprocessing used during training
df["target_label"] = df["target_label"].astype(str).str.strip().str.lower()
valid_labels = {"anxiety", "depression", "stress", "normal"}
df = df[df["target_label"].isin(valid_labels)]

df["social_engagement"] = df["social_engagement"].map({
    "Low": 0, "Medium": 1, "High": 2
})

df = df.dropna()

# Features
X = df[[
    "depression_score", "anxiety_score", "stress_score",
    "sleep_quality", "exercise_freq", "screen_time",
    "social_engagement", "age"
]]

# Encode labels
y = le.transform(df["target_label"])

# Scale features
X_scaled = scaler.transform(X)

# Predict
y_pred = model.predict(X_scaled)

# Accuracy
accuracy = accuracy_score(y, y_pred)
print("Model Accuracy:", accuracy)
