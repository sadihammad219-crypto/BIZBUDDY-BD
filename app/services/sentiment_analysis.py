from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from typing import Sequence

from huggingface_hub import snapshot_download


MODEL_ID = "CobuildX-AI/cbx-indic-sentiment-classifier-36M"

MODEL_FILES = [
    "cbx_sentiment.py",
    "cbx_config.json",
    "config.json",
    "model.safetensors",
    "tokenizer.json",
    "tokenizer_config.json",
]


class SentimentAnalyzer:
    def __init__(self, batch_size: int = 16):
        if batch_size < 1:
            raise ValueError("batch_size must be greater than zero.")

        self.batch_size = batch_size

        print(f"Downloading/loading official model: {MODEL_ID}")

        model_dir = Path(
            snapshot_download(
                repo_id=MODEL_ID,
                allow_patterns=MODEL_FILES,
            )
        )

        # Load the model publisher's official implementation.
        loader_path = Path(__file__).with_name("cbx_sentiment.py")

        spec = importlib.util.spec_from_file_location(
            "cbx_sentiment_official",
            loader_path,
        )

        if spec is None or spec.loader is None:
            raise ImportError(
                f"Could not load official model implementation: {loader_path}"
            )

        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)

        self.classifier = module.SentimentClassifier(
            path=str(model_dir)
        )

        print("Official sentiment model loaded successfully.")

    def predict(self, texts: Sequence[str]) -> list[dict]:
        if isinstance(texts, str):
            texts = [texts]

        clean_texts = [
            "" if text is None else str(text).strip()
            for text in texts
        ]

        predictions = []

        for start in range(0, len(clean_texts), self.batch_size):
            batch = clean_texts[start:start + self.batch_size]

            batch_results = self.classifier.classify(batch)

            for result in batch_results:
                label = result["label"]
                scores = result["scores"]

                predictions.append({
                    "predicted_sentiment": label,
                    "confidence": float(scores[label]),
                    "model": MODEL_ID,
                })

        if len(predictions) != len(clean_texts):
            raise RuntimeError(
                "Prediction count does not match input feedback count."
            )

        return predictions
