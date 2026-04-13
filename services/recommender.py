"""
services/recommender.py — Hybrid domain recommendation engine.
Combines Random Forest predictions with data-driven scoring.
"""
import json
from models import Skill, Domain, SkillDomainMap
from ml_model.predictor import predict_domains


def score_domains_data_driven(user_skill_names: list) -> list[dict]:
    """
    Score each domain by aggregating skill weights.
    Returns list of {domain, score, matched_skills, missing_required}
    """
    all_domains = Domain.query.all()
    user_skill_set = {s.lower() for s in user_skill_names}

    domain_scores = []
    for domain in all_domains:
        total_weight = 0.0
        earned_weight = 0.0
        matched = []
        missing_required = []

        for sdm in domain.skill_maps:
            total_weight += sdm.weight
            if sdm.skill.name.lower() in user_skill_set:
                earned_weight += sdm.weight
                matched.append(sdm.skill.name)
            elif sdm.is_required:
                missing_required.append(sdm.skill.name)

        score = (earned_weight / total_weight) if total_weight > 0 else 0.0
        domain_scores.append({
            "domain": domain.name,
            "score": round(score, 4),
            "matched_skills": matched,
            "missing_required": missing_required,
            "source": "data_driven"
        })

    domain_scores.sort(key=lambda x: x["score"], reverse=True)
    return domain_scores


def get_recommendations(user_skill_names: list, top_n: int = 5) -> list[dict]:
    """
    Hybrid approach: combine ML probabilities with data-driven scores.
    Returns top_n domains with blended confidence.
    """
    ml_preds = predict_domains(user_skill_names, top_n=len(Domain.query.all()))
    dd_scores = score_domains_data_driven(user_skill_names)

    # Create lookup dicts
    ml_map = {p["domain"]: p["confidence"] for p in ml_preds}
    dd_map = {d["domain"]: d for d in dd_scores}

    all_domains = [d["domain"] for d in dd_scores]

    results = []
    for domain_name in all_domains:
        ml_conf = ml_map.get(domain_name, 0.0)
        dd_info = dd_map.get(domain_name, {})
        dd_score = dd_info.get("score", 0.0)

        # Weighted blend: 60% data-driven, 40% ML
        blended = round(0.6 * dd_score + 0.4 * ml_conf, 4)

        results.append({
            "domain": domain_name,
            "confidence": blended,
            "ml_confidence": round(ml_conf, 4),
            "dd_score": round(dd_score, 4),
            "matched_skills": dd_info.get("matched_skills", []),
            "missing_required": dd_info.get("missing_required", []),
        })

    results.sort(key=lambda x: x["confidence"], reverse=True)
    return results[:top_n]
