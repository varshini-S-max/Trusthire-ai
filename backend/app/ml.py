"""Machine-learning text classifier (TF-IDF + Logistic Regression). Optional: the rule engine works without it."""
import logging

from . import config

log = logging.getLogger("trusthire.ml")
_model = None
_info = {"available": False, "trained_on": 0, "source": None, "note": "Model not loaded."}


def _build(texts, labels):
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    pipe = make_pipeline(
        TfidfVectorizer(ngram_range=(1, 2), min_df=1, sublinear_tf=True, lowercase=True, stop_words="english"),
        LogisticRegression(max_iter=2000, class_weight="balanced", C=3.0))
    pipe.fit(texts, labels)
    return pipe


def train(csv_path=None, save=True):
    """Train on the bundled seed data or on a CSV with columns: text,label (1 = scam)."""
    import joblib
    if csv_path:
        import csv
        with open(csv_path, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        texts, labels = [r["text"] for r in rows], [int(r["label"]) for r in rows]
        source = f"custom CSV ({csv_path})"
    else:
        from .seed_data import LEGIT, SCAM
        texts, labels = SCAM + LEGIT, [1] * len(SCAM) + [0] * len(LEGIT)
        source = "bundled seed dataset"
    model = _build(texts, labels)
    if save:
        config.MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump({"model": model, "n": len(texts), "source": source}, config.MODEL_PATH)
    return model, len(texts), source


def load():
    """Load the saved model or train the seed model. Never raises - falls back to rules-only."""
    global _model, _info
    try:
        import joblib
        if config.MODEL_PATH.exists():
            try:
                blob = joblib.load(config.MODEL_PATH)
                _model, n, src = blob["model"], blob["n"], blob["source"]
            except Exception:
                _model, n, src = train()
        else:
            _model, n, src = train()
        _info = {"available": True, "trained_on": n, "source": src,
                 "note": "Small baseline model; contributes 20% of the score. Retrain on your own data for better accuracy."}
    except Exception as e:  # sklearn missing etc.
        log.warning("ML model unavailable, using rule-based analysis only: %s", e)
        _model = None
        _info = {"available": False, "trained_on": 0, "source": None,
                 "note": f"ML unavailable ({e.__class__.__name__}); rule-based analysis is being used."}


def predict(text: str):
    """Probability (0-1) that the text resembles scam messages, or None if no model."""
    if _model is None:
        return None
    try:
        return float(_model.predict_proba([text[:6000]])[0][1])
    except Exception:
        return None


def info() -> dict:
    return dict(_info)
