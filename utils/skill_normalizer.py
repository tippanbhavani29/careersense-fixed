"""
utils/skill_normalizer.py — Normalize user-entered skills to canonical names.
"""
import json
from models import Skill


def normalize_skills(raw_skills: list) -> list[str]:
    """
    Given a list of raw user-entered skill strings, return canonical Skill names
    found in the database (using aliases).
    """
    all_skills = Skill.query.all()
    alias_map = {}  # alias_lower → canonical_name
    for skill in all_skills:
        alias_map[skill.name.lower()] = skill.name
        for alias in skill.get_aliases():
            alias_map[alias.lower()] = skill.name

    normalized = set()
    for raw in raw_skills:
        raw = raw.strip()
        if not raw:
            continue
        key = raw.lower()
        if key in alias_map:
            normalized.add(alias_map[key])
        else:
            # Partial match
            for alias, canonical in alias_map.items():
                if key in alias or alias in key:
                    normalized.add(canonical)
                    break

    return list(normalized)
