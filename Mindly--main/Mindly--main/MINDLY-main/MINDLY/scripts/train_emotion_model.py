import csv
from datetime import datetime
from pathlib import Path

import joblib
from sklearn.compose import ColumnTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline


# Lines 1-15: Set model, dataset, and output paths for the journal emotion classifier training flow.
BASE_DIR = Path(__file__).resolve().parents[1]
DATASET_PATH = BASE_DIR / "training" / "emotion_training_data.csv"
MODEL_DIR = BASE_DIR / "models"
MODEL_PATH = MODEL_DIR / "emotion_model.joblib"


# Lines 18-29: Read labeled training data from the CSV dataset file.
def load_dataset(dataset_path):
    texts = []
    labels = []
    with dataset_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            text = (row.get("text") or "").strip()
            label = (row.get("label") or "").strip()
            if not text or not label:
                continue
            texts.append(text)
            labels.append(label)
    return texts, labels


# Lines 32-66: Build the TF-IDF plus logistic regression pipeline used for emotion classification.
def build_pipeline():
    return Pipeline(
        [
            (
                "features",
                ColumnTransformer(
                    [
                        (
                            "word_tfidf",
                            TfidfVectorizer(
                                lowercase=True,
                                ngram_range=(1, 2),
                                min_df=1,
                                sublinear_tf=True,
                            ),
                            0,
                        ),
                        (
                            "char_tfidf",
                            TfidfVectorizer(
                                lowercase=True,
                                analyzer="char_wb",
                                ngram_range=(3, 5),
                                min_df=1,
                                sublinear_tf=True,
                            ),
                            0,
                        ),
                    ]
                ),
            ),
            (
                "clf",
                LogisticRegression(
                    max_iter=2000,
                    class_weight="balanced",
                    C=3.0,
                ),
            ),
        ]
    )


# Lines 69-97: Train, evaluate, and save the emotion model bundle for runtime journal prediction.
def main():
    texts, labels = load_dataset(DATASET_PATH)
    if len(texts) < 20:
        raise RuntimeError("Training dataset is too small.")

    x_train, x_test, y_train, y_test = train_test_split(
        texts,
        labels,
        test_size=0.2,
        random_state=42,
        stratify=labels,
    )

    model = build_pipeline()
    model.fit([[text] for text in x_train], y_train)

    predictions = model.predict([[text] for text in x_test])
    print("Emotion model evaluation")
    print(classification_report(y_test, predictions))

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {
            "model": model,
            "labels": list(model.classes_),
            "trained_at": datetime.utcnow().isoformat(timespec="seconds"),
            "dataset_size": len(texts),
        },
        MODEL_PATH,
    )
    print(f"Saved model to: {MODEL_PATH}")


if __name__ == "__main__":
    main()
