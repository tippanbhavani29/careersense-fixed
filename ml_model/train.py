"""
ml_model/train.py — Train and save the Random Forest classifier.
Run: python ml_model/train.py
"""
import os, sys, json
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import cross_val_score
import joblib

MODEL_PATH = os.path.join(os.path.dirname(__file__), 'rf_model.joblib')
META_PATH  = os.path.join(os.path.dirname(__file__), 'model_meta.json')


def build_training_data():
    """
    Build a synthetic but realistic training dataset from the seed mappings.
    Each row = binary skill vector → domain label.
    """
    from seed_data import SKILLS, DOMAINS, MAPPINGS

    skill_names = [s["name"] for s in SKILLS]
    domain_names = [d["name"] for d in DOMAINS]

    # Build skill→domain weight lookup
    sdmap = {}
    for (sname, dname, weight, required) in MAPPINGS:
        sdmap.setdefault(dname, {})[sname] = weight

    rows = []
    labels = []
    rng = np.random.default_rng(42)

    for domain in domain_names:
        domain_skills = sdmap.get(domain, {})
        required_skills = [s for s, (_, _, _, req) in
                           [(m[0], m) for m in MAPPINGS if m[1] == domain and m[3]] + []
                           for s in []]
        # Rebuild required
        required_skills = [m[0] for m in MAPPINGS if m[1] == domain and m[3]]
        optional_skills = [m[0] for m in MAPPINGS if m[1] == domain and not m[3]]

        # Generate 80 positive examples per domain
        for _ in range(80):
            vec = [0.0] * len(skill_names)
            # Always include most required skills
            for sk in required_skills:
                if sk in skill_names and rng.random() > 0.2:
                    idx = skill_names.index(sk)
                    vec[idx] = rng.uniform(0.6, 1.0)
            # Include some optional skills
            for sk in optional_skills:
                if sk in skill_names and rng.random() > 0.5:
                    idx = skill_names.index(sk)
                    vec[idx] = rng.uniform(0.3, 1.0)
            # Add some noise skills from other domains
            noise_count = rng.integers(0, 4)
            for _ in range(noise_count):
                idx = rng.integers(0, len(skill_names))
                vec[idx] = rng.uniform(0.1, 0.5)
            rows.append(vec)
            labels.append(domain)

        # Generate 20 partial/beginner examples
        for _ in range(20):
            vec = [0.0] * len(skill_names)
            for sk in required_skills[:max(1, len(required_skills)//2)]:
                if sk in skill_names and rng.random() > 0.3:
                    idx = skill_names.index(sk)
                    vec[idx] = rng.uniform(0.3, 0.7)
            rows.append(vec)
            labels.append(domain)

    return np.array(rows), np.array(labels), skill_names, domain_names


def train():
    print("Building training data...")
    X, y, skill_names, domain_names = build_training_data()

    le = LabelEncoder()
    y_enc = le.fit_transform(y)

    print(f"Training set: {X.shape[0]} samples, {X.shape[1]} features, {len(domain_names)} classes")

    clf = RandomForestClassifier(
        n_estimators=300,
        max_depth=20,
        min_samples_leaf=2,
        max_features='sqrt',
        class_weight='balanced',
        random_state=42,
        n_jobs=-1
    )
    clf.fit(X, y_enc)

    cv_scores = cross_val_score(clf, X, y_enc, cv=5, scoring='accuracy')
    print(f"Cross-validation accuracy: {cv_scores.mean():.3f} ± {cv_scores.std():.3f}")

    joblib.dump(clf, MODEL_PATH)
    meta = {
        "skill_names": skill_names,
        "domain_names": list(le.classes_),
        "label_encoder_classes": list(le.classes_),
        "cv_accuracy": round(float(cv_scores.mean()), 4)
    }
    with open(META_PATH, 'w') as f:
        json.dump(meta, f, indent=2)

    print(f"✅ Model saved to {MODEL_PATH}")
    print(f"✅ Metadata saved to {META_PATH}")
    return clf, meta


if __name__ == '__main__':
    train()
