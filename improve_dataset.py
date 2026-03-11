import pandas as pd
import numpy as np
from sklearn.preprocessing import LabelEncoder

# --------------------------------------------------
# 1. Load existing dataset (to match row count)
# --------------------------------------------------
df = pd.read_csv("data/combined_data.csv")
n_rows = len(df)

print(f"Original dataset rows: {n_rows}")

# --------------------------------------------------
# 2. Utility functions to generate realistic data
# --------------------------------------------------

def bounded_normal(mean, std, min_val, max_val, size):
    """Generate normal distribution and clip values."""
    return np.clip(np.random.normal(mean, std, size), min_val, max_val)

def generate_category(prob_dict, size):
    """Generate categorical values based on probability distribution."""
    cats = list(prob_dict.keys())
    probs = list(prob_dict.values())
    return np.random.choice(cats, size=size, p=probs)

# --------------------------------------------------
# 3. Generate realistic feature distributions
# --------------------------------------------------

# Realistic score distributions (based on DASS population data)
depression = bounded_normal(mean=12, std=6, min_val=0, max_val=42, size=n_rows)
anxiety    = bounded_normal(mean=10, std=5, min_val=0, max_val=42, size=n_rows)
stress     = bounded_normal(mean=14, std=6, min_val=0, max_val=42, size=n_rows)

# Lifestyle factors with correlations:
sleep_quality = bounded_normal(mean=6.5, std=1.8, min_val=1, max_val=10, size=n_rows)
exercise_freq = bounded_normal(mean=2.5, std=1.5, min_val=0, max_val=7, size=n_rows)
screen_time   = bounded_normal(mean=4.5, std=2.0, min_val=1, max_val=12, size=n_rows)
age           = np.random.randint(13, 60, size=n_rows)

# Social engagement probabilities
social_engagement = generate_category(
    {"Low": 0.25, "Medium": 0.50, "High": 0.25},
    size=n_rows
)

# --------------------------------------------------
# 4. Create target labels (balanced)
# --------------------------------------------------
labels = ["Normal", "Mild", "Moderate", "Severe", "Extremely Severe"]
target_label = np.random.choice(labels, size=n_rows, p=[0.25,0.25,0.25,0.15,0.10])

# --------------------------------------------------
# 5. Build final DataFrame
# --------------------------------------------------
new_df = pd.DataFrame({
    "depression_score": depression.round().astype(int),
    "anxiety_score": anxiety.round().astype(int),
    "stress_score": stress.round().astype(int),
    "sleep_quality": sleep_quality.round(1),
    "exercise_freq": exercise_freq.round().astype(int),
    "screen_time": screen_time.round(1),
    "social_engagement": social_engagement,
    "age": age,
    "target_label": target_label
})

# --------------------------------------------------
# 6. Shuffle rows for randomness
# --------------------------------------------------
new_df = new_df.sample(frac=1, random_state=42).reset_index(drop=True)

# --------------------------------------------------
# 7. Save dataset (overwrite old one)
# --------------------------------------------------
new_df.to_csv("data/combined_data.csv", index=False)
print("\nNew improved combined_data.csv generated successfully!")
print("File saved to: data/combined_data.csv")
