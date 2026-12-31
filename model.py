"""Lesson 3. Can a small decision tree recognize an occupied room?"""

import pandas as pd
from prepare import OUTPUT, prepare
from sklearn.metrics import confusion_matrix
from sklearn.tree import DecisionTreeClassifier

FEATURES = ["light_lux", "temperature_c", "sound_v", "motion", "co2_ppm"]
CUTOFF = "2018-01-01"
MOTION = "Motion only"
ALL = "Tree with light"
NO_LIGHT = "Tree without light"


def evaluate(data):
    # Keep later readings separate. Nearby readings can be almost identical.
    train = data[data["timestamp"] < CUTOFF]
    test = data[data["timestamp"] >= CUTOFF].copy()
    if train["occupied"].nunique() < 2 or test["occupied"].nunique() < 2:
        raise ValueError("Both time periods must have empty and occupied readings.")

    # If either motion sensor fires, this simple rule says occupied.
    test[MOTION] = test["motion"]
    models = {}
    experiments = {
        ALL: FEATURES,
        NO_LIGHT: [f for f in FEATURES if f != "light_lux"],
    }
    for name, columns in experiments.items():
        tree = DecisionTreeClassifier(max_depth=4, min_samples_leaf=15, random_state=42)
        tree.fit(train[columns], train["occupied"])
        test[name] = tree.predict(test[columns])
        models[name] = tree

    scores = []
    for name in [MOTION, ALL, NO_LIGHT]:
        tn, fp, fn, tp = confusion_matrix(test["occupied"], test[name], labels=[0, 1]).ravel()
        scores.append(
            {
                "Method": name,
                "Accuracy": (tp + tn) / len(test),
                "Recall": tp / (tp + fn),  # Of occupied readings, how many did we find?
                "Precision": tp / max(1, tp + fp),
                "Missed": fn,
                "False alarms": fp,
            }
        )
    return models, test, pd.DataFrame(scores).set_index("Method")


if __name__ == "__main__":
    data, _ = prepare()
    models, test, scores = evaluate(data)
    print(f"December training rows: {len(data) - len(test):,}")
    print(f"January test rows: {len(test):,}")
    print(scores.round(4).to_string())
    OUTPUT.mkdir(parents=True, exist_ok=True)
    scores.to_csv(OUTPUT / "model_scores.csv")
    test.to_csv(OUTPUT / "test_predictions.csv", index=False)
