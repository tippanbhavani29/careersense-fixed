"""
ml_model/predictor.py — Load model and predict domain probabilities.
"""
import os, json
import numpy as np
import joblib

MODEL_PATH = os.path.join(os.path.dirname(__file__), 'rf_model.joblib')
META_PATH  = os.path.join(os.path.dirname(__file__), 'model_meta.json')

_clf = None
_meta = None


def _load():
    global _clf, _meta
    if _clf is None:
        if not os.path.exists(MODEL_PATH):
            from ml_model.train import train
            train()
        _clf = joblib.load(MODEL_PATH)
        with open(META_PATH) as f:
            _meta = json.load(f)
    return _clf, _meta


def predict_domains(user_skill_names: list, top_n: int = 5) -> list[dict]:
    """
    Given a list of skill names, return top_n domain predictions with confidence.
    Returns: [{"domain": str, "confidence": float, "source": "ml"}, ...]
    """
    clf, meta = _load()
    skill_names = meta["skill_names"]
    domain_names = meta["domain_names"]

    # Build feature vector
    vec = np.zeros(len(skill_names))
    for skill in user_skill_names:
        skill_lower = skill.lower().strip()
        for i, sn in enumerate(skill_names):
            if sn.lower() == skill_lower:
                vec[i] = 1.0
                break

    probs = clf.predict_proba([vec])[0]
    top_indices = np.argsort(probs)[::-1][:top_n]
    return [
        {"domain": domain_names[i], "confidence": round(float(probs[i]), 4), "source": "ml"}
        for i in top_indices if probs[i] > 0.01
    ]
