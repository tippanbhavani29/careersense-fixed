"""
services/assessment_service.py — Generate and evaluate assessments.
"""
import json, random
from datetime import datetime
from models import db, Question, Assessment, Result, Domain, Progress
from services.skill_gap import analyze_skill_gap


def generate_assessment(user_id: int, top_domains: list, user_skill_names: list,
                        n_questions: int = 15) -> Assessment:
    """
    Build a fresh assessment for the user based on their top predicted domains.
    Selects a balanced mix of easy/medium/hard questions across domains.
    Avoids repeating questions the user has seen before.
    """
    # Get previously seen question IDs
    prev_assessments = Assessment.query.filter_by(user_id=user_id).all()
    seen_ids = set()
    for pa in prev_assessments:
        if pa.questions_data:
            seen_ids.update(json.loads(pa.questions_data))

    # Get domain objects
    domain_objs = Domain.query.filter(Domain.name.in_(top_domains)).all()
    if not domain_objs:
        domain_objs = Domain.query.limit(3).all()

    domain_ids = [d.id for d in domain_objs]

    # Fetch available questions per difficulty
    def get_qs(difficulty, limit):
        qs = Question.query.filter(
            Question.domain_id.in_(domain_ids),
            Question.difficulty == difficulty,
            ~Question.id.in_(seen_ids) if seen_ids else True
        ).all()
        random.shuffle(qs)
        return qs[:limit]

    easy   = get_qs('easy',   n_questions // 3)
    medium = get_qs('medium', n_questions // 3)
    hard   = get_qs('hard',   n_questions - 2*(n_questions//3))

    # Fallback: if not enough new questions, reuse old ones
    all_selected = easy + medium + hard
    if len(all_selected) < 5:
        fallback = Question.query.filter(Question.domain_id.in_(domain_ids)).all()
        random.shuffle(fallback)
        all_selected = fallback[:n_questions]

    random.shuffle(all_selected)
    question_ids = [q.id for q in all_selected]

    assessment = Assessment(
        user_id=user_id,
        domains_tested=json.dumps(top_domains),
        questions_data=json.dumps(question_ids),
        answers_data=json.dumps({}),
        status='pending'
    )
    db.session.add(assessment)
    db.session.commit()
    return assessment


def evaluate_assessment(assessment: Assessment, answers: dict,
                        user_skill_names: list) -> Result:
    """
    Score submitted answers, compute per-domain breakdowns, identify weak/strong skills.
    answers: {str(question_id): "a"/"b"/"c"/"d"}
    """
    question_ids = json.loads(assessment.questions_data)
    questions = {q.id: q for q in Question.query.filter(Question.id.in_(question_ids)).all()}

    correct = 0
    domain_correct = {}
    domain_total = {}
    strong_skill_ids = set()
    weak_skill_ids = set()

    for qid_str, user_ans in answers.items():
        qid = int(qid_str)
        q = questions.get(qid)
        if not q:
            continue
        domain_name = q.domain.name
        domain_total[domain_name] = domain_total.get(domain_name, 0) + 1

        if user_ans == q.correct_option:
            correct += 1
            domain_correct[domain_name] = domain_correct.get(domain_name, 0) + 1
            if q.skill_id:
                strong_skill_ids.add(q.skill_id)
        else:
            if q.skill_id:
                weak_skill_ids.add(q.skill_id)

    total = len(question_ids)
    overall_score = round((correct / total) * 100, 1) if total > 0 else 0.0

    domain_scores = {}
    for dn, tot in domain_total.items():
        corr = domain_correct.get(dn, 0)
        domain_scores[dn] = round((corr / tot) * 100, 1) if tot > 0 else 0.0

    # Resolve skill names
    from models import Skill
    strong_skills = [Skill.query.get(sid).name for sid in strong_skill_ids if Skill.query.get(sid)]
    weak_skills   = [Skill.query.get(sid).name for sid in weak_skill_ids   if Skill.query.get(sid)]

    # Skill gap analysis for top domain
    domains_tested = json.loads(assessment.domains_tested)
    top_domain = domains_tested[0] if domains_tested else None
    gap_data = analyze_skill_gap(user_skill_names, top_domain) if top_domain else {}
    missing_skills = gap_data.get("missing_skills", [])
    recommendations = gap_data.get("recommendations", [])

    # Save assessment result
    assessment.answers_data = json.dumps(answers)
    assessment.score = overall_score
    assessment.domain_scores = json.dumps(domain_scores)
    assessment.completed_at = datetime.utcnow()
    assessment.status = 'completed'

    result = Result(
        assessment_id=assessment.id,
        user_id=assessment.user_id,
        overall_score=overall_score,
        domain_scores=json.dumps(domain_scores),
        strong_skills=json.dumps(strong_skills),
        weak_skills=json.dumps(weak_skills),
        missing_skills=json.dumps(missing_skills),
        top_domains=json.dumps(domains_tested),
        recommendations=json.dumps(recommendations)
    )
    db.session.add(result)

    # Log progress
    progress = Progress(
        user_id=assessment.user_id,
        assessment_id=assessment.id,
        event_type='assessment',
        score=overall_score,
        details=json.dumps({"domain_scores": domain_scores})
    )
    db.session.add(progress)
    db.session.commit()
    return result
