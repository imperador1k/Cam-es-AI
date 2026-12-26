"""Inspeção offline do classificador TF-IDF exportado, sem execução de ações."""

import argparse
import json
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion
from train import normalize


class Classifier:
    def __init__(self, folder: Path):
        config = json.loads((folder / "features.json").read_text())
        parts = []
        for key, analyzer, limits in [
            ("word", "word", (1, 2)),
            ("char", "char_wb", (3, 5)),
        ]:
            data = config[key]
            vectorizer = TfidfVectorizer(
                analyzer=analyzer, ngram_range=limits, vocabulary=data["terms"]
            )
            vectorizer.fit(["inicializar"])
            vectorizer.idf_ = np.asarray(data["idf"])
            parts.append((key, vectorizer))
        self.features = FeatureUnion(parts)
        with np.load(folder / "tfidf.npz", allow_pickle=False) as archive:
            self.classes = archive["classes"]
            self.weights = archive["weights"]
            self.bias = archive["bias"]

    def predict(self, texts):
        x = self.features.transform([normalize(t) for t in texts])
        scores = x @ self.weights.T + self.bias
        return self.classes[scores.argmax(axis=1)]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("text")
    args = parser.parse_args()
    print(Classifier(args.folder).predict([args.text])[0])
