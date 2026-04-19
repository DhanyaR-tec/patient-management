import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import accuracy_score
import joblib
import os

# 1. Load dataset with absolute path
file_path = r"C:\Users\dhany\OneDrive\Documents\patient_management\diabetes.csv"
data = pd.read_csv(file_path)

# 2. Features (X) and target (y)
X = data.drop("Outcome", axis=1)
y = data["Outcome"]

# 3. Train-test split
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# 4. Train Decision Tree
clf = DecisionTreeClassifier(max_depth=5, random_state=42)
clf.fit(X_train, y_train)

# 5. Evaluate
y_pred = clf.predict(X_test)
print("Accuracy:", accuracy_score(y_test, y_pred))

# 6. Save model
joblib.dump(clf, "model.pkl")
print("Model saved as model.pkl")