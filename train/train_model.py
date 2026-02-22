import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score
import joblib

# Load dataset
df = pd.read_csv("data/boot_training_data.csv")

# Define feature columns
feature_columns = [
    "boot_error_count",
    "disk_error_count",
    "mem_free_mb",
    "swap_used_mb",
    "raid_degraded",
    "root_disk_count"
]

X = df[feature_columns]
y = df["boot_failure"]

# Train-test split
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)

# Train model
model = LogisticRegression(max_iter=1000)
model.fit(X_train, y_train)

# Evaluate
y_pred = model.predict(X_test)

print("\nModel Accuracy:", accuracy_score(y_test, y_pred))
print("\nClassification Report:\n")
print(classification_report(y_test, y_pred))

# Save model
joblib.dump(model, "models/boot_model.pkl")
print("\nModel saved at models/boot_model.pkl")
