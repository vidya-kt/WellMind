# train_lightgbm_model_fixed.py
import os, joblib, json
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split, GridSearchCV
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import classification_report, accuracy_score
from lightgbm import LGBMClassifier
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import log_loss

# ---- config ----
data_path = "data/combined_data_new1.csv"
model_dir = "models"
os.makedirs(model_dir, exist_ok=True)

# ---- load CSV ----
df = pd.read_csv(data_path)

# ---- FIX LABEL INCONSISTENCIES (FINAL VERSION) ----
df["target_label"] = (
    df["target_label"]
    .astype(str)
    .str.strip()
    .str.lower()
)

# Ensure only valid labels exist
valid_labels = {"anxiety", "depression", "stress", "normal"}
df = df[df["target_label"].isin(valid_labels)]

# ---- Social engagement fix ----
df["social_engagement"] = df["social_engagement"].map({
    "Low": 0, "Medium": 1, "High": 2
})

df = df.dropna()

# ---- Features ----
X = df[[
    "depression_score", "anxiety_score", "stress_score",
    "sleep_quality", "exercise_freq", "screen_time",
    "social_engagement", "age"
]]
y = df["target_label"]

# ---- LabelEncoder ----
le = LabelEncoder()
y_enc = le.fit_transform(y)

# ---- Split 70/15/15 ----
X_train_full, X_temp, y_train_full, y_temp = train_test_split(
    X, y_enc, test_size=0.30, stratify=y_enc, random_state=42
)

X_val, X_test, y_val, y_test = train_test_split(
    X_temp, y_temp, test_size=0.50, stratify=y_temp, random_state=42
)

# ---- Scaling ----
scaler = StandardScaler()
X_train_s = scaler.fit_transform(X_train_full)
X_val_s = scaler.transform(X_val)
X_test_s = scaler.transform(X_test)

# ---- LightGBM model ----
lgb = LGBMClassifier(
    objective="multiclass",
    num_class=len(np.unique(y_enc)),
    random_state=42,
    n_jobs=-1
)

param_grid = {
    "n_estimators": [200, 400],
    "learning_rate": [0.05, 0.1],
    "max_depth": [4, 6]
}

grid = GridSearchCV(
    lgb, param_grid, cv=3,
    scoring="accuracy", n_jobs=-1, verbose=1
)
grid.fit(X_train_s, y_train_full)
best = grid.best_estimator_

print("\nBest params:", grid.best_params_)

# ---- Raw model evaluation ----
y_val_pred = best.predict(X_val_s)
y_test_pred = best.predict(X_test_s)

print("\nValidation accuracy:", accuracy_score(y_val, y_val_pred))
print("Test accuracy:", accuracy_score(y_test, y_test_pred))
print("\nClassification report:\n")
print(classification_report(y_test, y_test_pred, target_names=le.classes_))

# ---- Calibration using validation set ----
calibrator = CalibratedClassifierCV(best, method="isotonic", cv="prefit")
calibrator.fit(X_val_s, y_val)

# ---- Evaluate calibrated model ----
y_prob_test = calibrator.predict_proba(X_test_s)
y_pred_test_cal = np.argmax(y_prob_test, axis=1)

print("\nCalibrated Test Accuracy:", accuracy_score(y_test, y_pred_test_cal))
print("\nClassification report (calibrated):\n")
print(classification_report(y_test, y_pred_test_cal, target_names=le.classes_))

# ---- Diagnostics ----
ll = log_loss(y_test, y_prob_test)
y_onehot = np.eye(y_prob_test.shape[1])[y_test]
brier = np.mean(np.sum((y_prob_test - y_onehot)**2, axis=1))
entropy = -np.sum(y_prob_test * np.log(y_prob_test + 1e-12), axis=1)

print("\nLog loss:", ll)
print("Brier score:", brier)
print("Avg entropy:", np.mean(entropy))
print("Max entropy:", np.max(entropy))
print("Theory max entropy:", np.log(y_prob_test.shape[1]))

# ---- Save artifacts ----
joblib.dump(best, os.path.join(model_dir, "lgbm_combined.pkl"))
joblib.dump(calibrator, os.path.join(model_dir, "lgbm_calibrated.pkl"))
joblib.dump(scaler, os.path.join(model_dir, "scaler_combined.pkl"))
joblib.dump(le, os.path.join(model_dir, "label_encoder_combined.pkl"))

with open(os.path.join(model_dir, "best_params_lgbm.json"), "w") as f:
    json.dump(grid.best_params_, f)

print("\nAll models saved successfully!")
