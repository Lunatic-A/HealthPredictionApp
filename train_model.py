import pandas as pd
from sklearn.tree import DecisionTreeClassifier
import pickle

data = {
    "glucose": [90, 140, 100, 130, 95, 85, 115, 150],
    "haemoglobin": [14, 13, 10, 12, 15, 11, 14, 13],
    "cholesterol": [180, 220, 170, 210, 160, 190, 185, 240],
    "result": [
        "Normal Health Status",
        "Risk of Diabetes",
        "Possible Anemia",
        "Risk of Diabetes",
        "Normal Health Status",
        "Possible Anemia",
        "Pre-Diabetic Risk",
        "High Cholesterol Risk"
    ]
}

df = pd.DataFrame(data)

X = df[["glucose", "haemoglobin", "cholesterol"]]
y = df["result"]

model = DecisionTreeClassifier()
model.fit(X, y)

with open("health_model.pkl", "wb") as f:
    pickle.dump(model, f)

print("Model trained successfully!")