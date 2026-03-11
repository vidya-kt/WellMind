import os
import json
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.metrics import accuracy_score, f1_score, log_loss
from sklearn.calibration import CalibratedClassifierCV
from lightgbm import LGBMClassifier

# ---------------------------------------
# 1. Load & Clean Data (matches your code)
# ---------------------------------------
data_path = "data/combined_data_new1.csv"
df = pd.read_csv(data_path)

df["target_label"] = df["target_label"].astype(str).str.strip().str.lower()
df = df[df["target_label"].isin({"anxiety", "depression", "stress", "normal"})]

df["social_engagement"] = df["social_engagement"].map({"Low": 0, "Medium": 1, "High": 2})
df = df.dropna()

# ---------------------------------------
# 2. Feature Groups
# ---------------------------------------

# Model A (full features)
features_A = [
    "depression_score", "anxiety_score", "stress_score",
    "sleep_quality", "exercise_freq", "screen_time",
    "social_engagement", "age"
]

# Model B (DASS only)
features_B = [
    "depression_score", "anxiety_score", "stress_score"
]

target = "target_label"

X_A = df[features_A]
X_B = df[features_B]
y = df[target]

# ---------------------------------------
# 3. Encode labels
# ---------------------------------------
le = LabelEncoder()
y_enc = le.fit_transform(y)

# ---------------------------------------
# 4. Train/Test Split (70/30)
# ---------------------------------------
X_A_train, X_A_test, y_train, y_test = train_test_split(
    X_A, y_enc, test_size=0.30, stratify=y_enc, random_state=42
)

X_B_train, X_B_test, _, _ = train_test_split(
    X_B, y_enc, test_size=0.30, stratify=y_enc, random_state=42
)

# ---------------------------------------
# 5. Scale (matches your main model)
# ---------------------------------------
scaler_A = StandardScaler()
X_A_train_s = scaler_A.fit_transform(X_A_train)
X_A_test_s = scaler_A.transform(X_A_test)

scaler_B = StandardScaler()
X_B_train_s = scaler_B.fit_transform(X_B_train)
X_B_test_s = scaler_B.transform(X_B_test)

# ---------------------------------------
# 6. Train LightGBM Models
# ---------------------------------------
params = dict(
    objective="multiclass",
    num_class=len(le.classes_),
    random_state=42,
    n_estimators=300,
    learning_rate=0.05,
    max_depth=5
)

model_A = LGBMClassifier(**params)
model_B = LGBMClassifier(**params)

model_A.fit(X_A_train_s, y_train)
model_B.fit(X_B_train_s, y_train)

# ---------------------------------------
# 7. Calibration (isotonic, same as your main model)
# ---------------------------------------
cal_A = CalibratedClassifierCV(model_A, method="isotonic", cv="prefit")
cal_B = CalibratedClassifierCV(model_B, method="isotonic", cv="prefit")

cal_A.fit(X_A_train_s, y_train)
cal_B.fit(X_B_train_s, y_train)

# ---------------------------------------
# 8. Predictions
# ---------------------------------------
prob_A = cal_A.predict_proba(X_A_test_s)
prob_B = cal_B.predict_proba(X_B_test_s)

pred_A = np.argmax(prob_A, axis=1)
pred_B = np.argmax(prob_B, axis=1)

# ---------------------------------------
# 9. Evaluation Metrics
# ---------------------------------------
def ece(prob, true):
    """Simple Expected Calibration Error approximation"""
    confidences = np.max(prob, axis=1)
    correctness = (np.argmax(prob, axis=1) == true).astype(int)
    return np.abs(confidences - correctness).mean()

metrics = {
    "accuracy": accuracy_score,
    "f1_macro": lambda y_t, y_p: f1_score(y_t, y_p, average="macro"),
    "log_loss": lambda y_t, prob: log_loss(y_t, prob),
    "calibration_error": ece
}

results = {
    "Model_A_DASS_plus_lifestyle": {
        "accuracy": metrics["accuracy"](y_test, pred_A),
        "f1_macro": metrics["f1_macro"](y_test, pred_A),
        "log_loss": metrics["log_loss"](y_test, prob_A),
        "calibration_error": metrics["calibration_error"](prob_A, y_test)
    },
    "Model_B_DASS_only": {
        "accuracy": metrics["accuracy"](y_test, pred_B),
        "f1_macro": metrics["f1_macro"](y_test, pred_B),
        "log_loss": metrics["log_loss"](y_test, prob_B),
        "calibration_error": metrics["calibration_error"](prob_B, y_test)
    }
}

print("\n==============================")
print("Ablation Study Results")
print("==============================")
print(json.dumps(results, indent=4))

# ---------------------------------------
# 10. Conclusion Logic
# ---------------------------------------
A = results["Model_A_DASS_plus_lifestyle"]
B = results["Model_B_DASS_only"]

print("\n==============================")
print("Conclusion")
print("==============================")

if (
    A["accuracy"] > B["accuracy"] + 0.01 or
    A["f1_macro"] > B["f1_macro"] + 0.01 or
    A["log_loss"] < B["log_loss"] - 0.02
):
    print("✔ Lifestyle features improve prediction. They are meaningful and helpful.")
else:
    print("⚠ Lifestyle features add little value. Consider adding more lifestyle data.")
