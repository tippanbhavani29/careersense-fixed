"""
services/skill_gap.py — Skill gap analysis and actionable recommendations.
"""
from models import Domain, SkillDomainMap, Skill


def analyze_skill_gap(user_skill_names: list, domain_name: str) -> dict:
    """
    Compare user skills against domain requirements.
    Returns detailed gap analysis with actionable next steps.
    """
    domain = Domain.query.filter_by(name=domain_name).first()
    if not domain:
        return {"error": "Domain not found"}

    user_lower = {s.lower() for s in user_skill_names}

    required_skills = []
    optional_skills = []
    matched_required = []
    matched_optional = []
    missing_required = []
    missing_optional = []

    for sdm in domain.skill_maps:
        skill_name = sdm.skill.name
        if sdm.is_required:
            required_skills.append(skill_name)
            if skill_name.lower() in user_lower:
                matched_required.append(skill_name)
            else:
                missing_required.append({"skill": skill_name, "weight": sdm.weight})
        else:
            optional_skills.append(skill_name)
            if skill_name.lower() in user_lower:
                matched_optional.append(skill_name)
            else:
                missing_optional.append({"skill": skill_name, "weight": sdm.weight})

    # Sort missing by weight (most impactful first)
    missing_required.sort(key=lambda x: x["weight"], reverse=True)
    missing_optional.sort(key=lambda x: x["weight"], reverse=True)

    # Readiness score
    total_req = len(required_skills)
    matched_req_count = len(matched_required)
    readiness = round((matched_req_count / total_req) * 100, 1) if total_req > 0 else 0.0

    # Recommendations
    recommendations = []
    for item in missing_required[:3]:
        recommendations.append(f"Learn {item['skill']} — it's a core requirement for {domain_name}")
    for item in missing_optional[:2]:
        recommendations.append(f"Consider picking up {item['skill']} to strengthen your {domain_name} profile")

    return {
        "domain": domain_name,
        "readiness_pct": readiness,
        "matched_required": matched_required,
        "matched_optional": matched_optional,
        "missing_skills": [m["skill"] for m in missing_required],
        "missing_optional": [m["skill"] for m in missing_optional],
        "recommendations": recommendations,
        "total_required": total_req,
        "matched_required_count": matched_req_count,
    }
