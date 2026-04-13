import json
import random
from models import BuddyResource
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from models import db, Skill, UserSkill, Assessment, Result, Roadmap, Progress, Domain, Question
from services.recommender import get_recommendations
from services.assessment_service import generate_assessment, evaluate_assessment
from services.skill_gap import analyze_skill_gap
from services.roadmap_service import generate_roadmap, update_phase_completion
from utils.skill_normalizer import normalize_skills
from models import BuddySession
from datetime import datetime

main_bp = Blueprint('main', __name__)


# ── LANDING ──────────────────────────────────────────────────────────────────
@main_bp.route('/')
def index():
    from flask_login import current_user
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    return render_template('index.html')


# ── DASHBOARD ─────────────────────────────────────────────────────────────────
@main_bp.route('/dashboard')
@login_required
def dashboard():
    # Get user skills
    user_skills = UserSkill.query.filter_by(user_id=current_user.id).all()
    skill_names = [us.skill.name for us in user_skills]

    # Get recommendations
    recommendations = []
    if skill_names:
        recommendations = get_recommendations(skill_names, top_n=5)

    # Latest result
    latest_result = Result.query.filter_by(user_id=current_user.id)\
        .order_by(Result.created_at.desc()).first()

    # Progress trend
    progress_logs = Progress.query.filter_by(user_id=current_user.id,
                                              event_type='assessment')\
        .order_by(Progress.logged_at.asc()).limit(10).all()

    score_trend = [{"date": p.logged_at.strftime("%b %d"), "score": p.score}
                   for p in progress_logs]

    # Next action
    next_action = _compute_next_action(current_user, user_skills, latest_result)

    return render_template('dashboard.html',
                           user=current_user,
                           skill_names=skill_names,
                           recommendations=recommendations,
                           latest_result=latest_result,
                           score_trend=score_trend,
                           next_action=next_action)


def _compute_next_action(user, user_skills, latest_result):
    # Suggest CareerBuddy chat as first option for new users
    if not user_skills:
        return {"type": "buddy", "message": "Chat with CareerBuddy AI to discover your skills and perfect career path",
                "url": url_for('buddy.index'), "label": "Start Career Discovery 🧠"}
    # Alternative: Add Skills manually
    # return {"type": "skills", "message": "Start by entering your skills to get personalized recommendations",
    #         "url": url_for('main.skills'), "label": "Add Skills"}
    if not latest_result:
        return {"type": "assessment", "message": "Take your first assessment to benchmark your knowledge",
                "url": url_for('main.start_assessment'), "label": "Take Assessment"}
    roadmap = Roadmap.query.filter_by(user_id=user.id).first()
    if not roadmap:
        return {"type": "roadmap", "message": "Generate a personalized learning roadmap",
                "url": url_for('main.roadmap'), "label": "Get Roadmap"}
    return {"type": "progress", "message": "Continue your learning roadmap",
            "url": url_for('main.roadmap'), "label": "View Roadmap"}


# ── SKILLS ────────────────────────────────────────────────────────────────────
@main_bp.route('/skills', methods=['GET', 'POST'])
@login_required
def skills():
    if request.method == 'POST':
        raw_input = request.form.get('skills_input', '')
        raw_list = [s.strip() for s in raw_input.replace(',', '\n').split('\n') if s.strip()]
        canonical = normalize_skills(raw_list)

        if not canonical:
            flash('No recognized skills found. Try common skills like "Python", "React", "SQL".', 'error')
            return redirect(url_for('main.skills'))

        # Clear and re-add
        UserSkill.query.filter_by(user_id=current_user.id).delete()
        for name in canonical:
            skill = Skill.query.filter_by(name=name).first()
            if skill:
                db.session.add(UserSkill(user_id=current_user.id, skill_id=skill.id))
        db.session.commit()

        flash(f'✅ {len(canonical)} skills saved successfully!', 'success')
        return redirect(url_for('main.dashboard'))

    # GET
    all_skills = Skill.query.order_by(Skill.category, Skill.name).all()
    user_skill_names = [us.skill.name for us in
                        UserSkill.query.filter_by(user_id=current_user.id).all()]
    categories = {}
    for s in all_skills:
        categories.setdefault(s.category, []).append(s.name)

    return render_template('skills.html', categories=categories,
                           user_skill_names=user_skill_names)


@main_bp.route('/api/chat-skills', methods=['POST'])
@login_required
def add_chat_skills():
    """Add skills detected from chat without breaking existing manual skills"""
    data = request.get_json()
    skills_to_add = data.get('skills', [])
    
    if not skills_to_add:
        return jsonify({"message": "No skills provided", "added": []}), 200
    
    # Normalize incoming skills
    normalized = normalize_skills(skills_to_add)
    
    if not normalized:
        return jsonify({"message": "No recognized skills", "added": []}), 200
    
    # Get existing skills
    existing_user_skills = UserSkill.query.filter_by(user_id=current_user.id).all()
    existing_skill_ids = set(us.skill_id for us in existing_user_skills)
    
    # Add new skills that aren't already present
    added_skills = []
    for skill_name in normalized:
        skill = Skill.query.filter_by(name=skill_name).first()
        if skill and skill.id not in existing_skill_ids:
            user_skill = UserSkill(user_id=current_user.id, skill_id=skill.id)
            db.session.add(user_skill)
            added_skills.append(skill_name)
            existing_skill_ids.add(skill.id)
    
    db.session.commit()
    
    return jsonify({
        "message": f"Added {len(added_skills)} new skills from chat",
        "added": added_skills
    }), 201

# ── ASSESSMENT ────────────────────────────────────────────────────────────────
@main_bp.route('/api/select-domain', methods=['POST'])
@login_required
def select_domain():
    """Select domain for assessment"""
    from flask import session as flask_session
    
    data = request.get_json()
    domain = data.get('domain', '').strip()
    
    if not domain:
        return jsonify({"success": False, "error": "Domain is required"}), 400
    
    # Validate domain exists
    domain_obj = Domain.query.filter_by(name=domain).first()
    if not domain_obj:
        return jsonify({"success": False, "error": "Invalid domain"}), 400
    
    # Save to session
    state = flask_session.get("career_state", {})
    state["domain"] = domain_obj.name
    flask_session["career_state"] = state
    flask_session.modified = True
    
    print(f"[ASSESSMENT] Domain selected: {domain_obj.name} for user {current_user.id}")
    return jsonify({"success": True, "domain": domain_obj.name})


@main_bp.route('/assessment/select', methods=['GET'])
@login_required
def select_assessment_domain():
    """Show domain selection page"""
    # Get all domains
    domains = Domain.query.order_by(Domain.name).all()
    
    # Get user skills to recommend matching domains
    user_skills = UserSkill.query.filter_by(user_id=current_user.id).all()
    user_skill_ids = set(us.skill_id for us in user_skills)
    
    # Get recommendations
    recommendations = []
    if user_skill_ids:
        from services.recommender import get_recommendations
        skill_names = [us.skill.name for us in user_skills]
        recommendations = get_recommendations(skill_names, top_n=5)
        recommended_domains = [r["domain"] for r in recommendations]
    else:
        recommended_domains = []
    
    return render_template('select_domain.html', 
                          domains=domains,
                          recommended_domains=recommended_domains)


# ── ASSESSMENT ────────────────────────────────────────────────────────────────
@main_bp.route('/assessment/start', methods=['GET', 'POST'])
@login_required
def start_assessment():
    from flask import session as flask_session
    from models import Question
    import random
    
    state = flask_session.get("career_state", {})
    domain = state.get("domain")
    confidence = state.get("confidence_rating")
    
    # ✅ STEP 1: CHECK IF DOMAIN IS SELECTED - IF NOT, REDIRECT
    if not domain:
        flash("Please select a domain first.", "warning")
        return redirect(url_for('main.select_assessment_domain'))
    
    # ── HANDLE FORM SUBMISSION (POST) ──────────────────────────────────────
    if request.method == 'POST':
        if not confidence:
            flash('Please select a confidence rating first.', 'warning')
            return render_template("assessment.html", show_confidence=True, questions=[])

        print(f"[ASSESSMENT] Form submitted processing answers...")

        try:
            domain = state.get("domain")
            question_ids_str = state.get("question_ids")
            if not question_ids_str:
                print("Error Question IDs missing in session")
                return redirect(url_for('main.start_assessment'))
            try:
                question_ids = json.loads(question_ids_str)
            except json.JSONDecodeError:
                print("Error decoding question IDs:", question_ids_str)
                flash("Invalid assessment data. Please try again.", "error")
                return redirect(url_for('main.start_assessment'))
            

            
            questions = {q.id: q for q in Question.query.filter(Question.id.in_(question_ids)).all()}

            if not questions:
                flash("Invalid assessment data.", "error")
                return redirect(url_for('main.dashboard'))

            # Collect answers (only from questions shown)
            answers = {}
            for qid in question_ids:
                ans = request.form.get(f'q_{qid}')
                if ans:
                    answers[str(qid)] = ans

            # Calculate score based on TOTAL questions shown (15), not just answered
            total_count = len(question_ids)
            correct_count = 0

            for qid_str, user_ans in answers.items():
                qid = int(qid_str)
                q = questions.get(qid)
                if q and str(user_ans).strip().lower() == str(q.correct_option).strip().lower():
                    correct_count += 1

            # Score is based on total questions shown, not answered
            score = round((correct_count / total_count) * 100, 1) if total_count > 0 else 0.0

            print(f"[ASSESSMENT] Score: {correct_count}/{total_count} = {score}%")

            # ✅ CREATE ASSESSMENT RECORD IN DATABASE
            domain_obj = Domain.query.filter(Domain.name.ilike(f"%{domain}%")).first()
            if not domain_obj:
                flash("Invalid domain selected.", "error")
                return redirect(url_for('main.dashboard'))

            assessment = Assessment(
                user_id=current_user.id,
                domains_tested=json.dumps([domain]),
                questions_data=json.dumps(question_ids),
                answers_data=json.dumps(answers),
                score=score,
                confidence_rating=confidence,
                completed_at=datetime.utcnow(),
                status='completed'
            )
            db.session.add(assessment)
            db.session.flush()  # Get assessment ID

            # ✅ CREATE RESULT RECORD
            result = Result(
                assessment_id=assessment.id,
                user_id=current_user.id,
                overall_score=score,
                domain_scores=json.dumps({domain: score}),
                strong_skills=json.dumps([]),
                weak_skills=json.dumps([]),
                missing_skills=json.dumps([]),
                top_domains=json.dumps([domain]),
                recommendations=json.dumps([])
            )
            db.session.add(result)

            # ✅ LOG PROGRESS
            progress = Progress(
                user_id=current_user.id,
                assessment_id=assessment.id,
                event_type='assessment',
                score=score,
                details=json.dumps({"correct": correct_count, "total": total_count})
            )
            db.session.add(progress)
            db.session.commit()

            print(f"[ASSESSMENT] Assessment #{assessment.id} saved, Result #{result.id} created")
            
            # ✅ CLEAN UP SESSION - REMOVE ASSESSMENT DATA FOR NEXT ASSESSMENT
            state.pop("question_ids", None)
            state.pop("test_score", None)
            # state.pop("confidence_rating", None)
            flask_session["career_state"] = state
            flask_session.modified = True
            
            return redirect(url_for('main.result', result_id=result.id))

        except Exception as e:
            db.session.rollback()
            print(f"[ERROR] Assessment submission: {str(e)}")
            flash(f"Error submitting assessment: {str(e)}", "error")
            return redirect(url_for('main.dashboard'))

    # ── HANDLE GET REQUEST ─────────────────────────────────────────────────
    if not confidence:
        print(f"[ASSESSMENT] No confidence rating yet for user {current_user.id}, showing confidence UI")
        return render_template("assessment.html", show_confidence=True, questions=[])

    # 🚀 LOAD QUESTIONS IF CONFIDENCE SET
    user_skills = UserSkill.query.filter_by(user_id=current_user.id).all()
    skill_names = [us.skill.name for us in user_skills]

    if not skill_names:
        flash('Please add your skills first.', 'error')
        return redirect(url_for('main.skills'))

    domain = state.get("domain")
    top_domains = [domain]

    if not domain:
        flash("Please select a domain first.", "warning")
        return redirect(url_for('main.dashboard'))

    # Load questions from selected domains
    all_questions = []

    skill_names = [s.lower() for s in skill_names]

    for domain_name in top_domains:
        domain_obj = Domain.query.filter_by(name=domain_name).first()

        if domain_obj:
            qs = Question.query.filter_by(domain_id=domain_obj.id).all()

            print("TOTAL QUESTIONS IN DOMAIN:", len(qs))

            skill_matched = []

            for q in qs:
                if hasattr(q, "skill") and q.skill:
                     if any(skill in q.skill.name.lower() or q.skill.name.lower() in skill for skill in skill_names):
                        skill_matched.append(q)
                elif any(skill in q.text.lower() for skill in skill_names):
                    skill_matched.append(q)

            # ✅ THIS MUST BE INSIDE domain loop
            if skill_matched:
                all_questions.extend(skill_matched)
            else:
                all_questions.extend(qs)

            # 🎯 use matched OR fallback
           

    if len(all_questions) < 15:
        print("⚠ Not enough questions, duplicating...")
        all_questions =  Question.query.all()
    easy = [q for q in all_questions if q.difficulty == 'easy']
    medium = [q for q in all_questions if q.difficulty == 'medium']
    hard = [q for q in all_questions if q.difficulty == 'hard']

    questions = []

    if easy:
        questions += random.sample(easy, min(5, len(easy)))
    if medium:
        questions += random.sample(medium, min(5, len(medium)))
    if hard:
        questions += random.sample(hard, min(5, len(hard)))

    # fallback fill
    if len(questions) < 15:
        remaining = list(set(all_questions) - set(questions))
        questions += random.sample(remaining, min(15 - len(questions), len(remaining)))

    random.shuffle(questions)

    
    question_ids = [q.id for q in questions]

    # ✅ STORE QUESTION IDS IN SESSION FOR VERIFICATION IN POST
    state["question_ids"] = json.dumps(question_ids)
    flask_session["career_state"] = state
    flask_session.modified = True

    print(f"[ASSESSMENT] Confidence={confidence}, Loaded {len(questions)} questions for user {current_user.id}")
    print("DOMAIN:", domain)
    print("USER SKILLS:", skill_names)
    print("FINAL QUESTIONS:", len(questions))
    return render_template(
        "assessment.html",
        show_confidence=False,
        questions=questions
    )


@main_bp.route('/assessment/<int:assessment_id>', methods=['GET', 'POST'])
@login_required
def take_assessment(assessment_id):
    from flask import session as flask_session
    
    assessment = Assessment.query.get_or_404(assessment_id)
    if assessment.user_id != current_user.id:
        flash('Access denied.', 'error')
        return redirect(url_for('main.dashboard'))

    if assessment.status == 'completed':
        result = Result.query.filter_by(assessment_id=assessment_id).first()
        return redirect(url_for('main.result', result_id=result.id if result else 0))

    from models import Question
    question_ids = json.loads(assessment.questions_data)
    questions = Question.query.filter(Question.id.in_(question_ids)).all()
    # Preserve order
    q_map = {q.id: q for q in questions}
    ordered_qs = [q_map[qid] for qid in question_ids if qid in q_map]

    # Check if confidence_rating is already set in session
    state = flask_session.get("career_state", {})
    confidence_rating = state.get("confidence_rating")
    show_confidence = not confidence_rating  # Show UI if confidence NOT set

    if request.method == 'POST':
        # Only process form if past confidence stage
        if confidence_rating:
            answers = {}
            for q in ordered_qs:
                ans = request.form.get(f'q_{q.id}')
                if ans:
                    answers[str(q.id)] = ans

            skill_names = [us.skill.name for us in
                           UserSkill.query.filter_by(user_id=current_user.id).all()]
            result = evaluate_assessment(assessment, answers, skill_names)
            return redirect(url_for('main.result', result_id=result.id))
        else:
            flash('Please select a confidence rating first.', 'warning')

    return render_template('assessment.html', assessment=assessment, questions=ordered_qs if not show_confidence else [], show_confidence=show_confidence)


@main_bp.route('/assessment/set-confidence', methods=['POST'])
@login_required
def set_confidence():
    """Save confidence rating to session before starting assessment"""
    from flask import session as flask_session
    
    data = request.get_json()
    rating = data.get('rating')
    
    if not rating:
        return jsonify({"success": False, "error": "Rating is required"}), 400
    
    try:
        rating = int(rating)
        if rating < 1 or rating > 5:
            return jsonify({"success": False, "error": "Rating must be 1-5"}), 400
    except (ValueError, TypeError):
        return jsonify({"success": False, "error": "Invalid rating"}), 400
    
    # Save to session
    state = flask_session.get("career_state", {})
    state["confidence_rating"] = rating
    flask_session["career_state"] = state
    flask_session.modified = True
    
    print(f"[ASSESSMENT] Confidence rating set to {rating} for user {current_user.id}")
    return jsonify({"success": True})


# ── RESULTS ───────────────────────────────────────────────────────────────────
@main_bp.route('/result/<int:result_id>')
@login_required
def result(result_id):
    res = Result.query.get_or_404(result_id)
    if res.user_id != current_user.id:
        flash('Access denied.', 'error')
        return redirect(url_for('main.dashboard'))

    domain_scores = json.loads(res.domain_scores or "{}")
    strong_skills = json.loads(res.strong_skills)
    weak_skills   = json.loads(res.weak_skills)
    missing_skills = json.loads(res.missing_skills)
    top_domains = json.loads(res.top_domains)
    recommendations = json.loads(res.recommendations)
    
    # Get confidence rating from Assessment
    assessment = res.assessment
    confidence = assessment.confidence_rating if assessment and assessment.confidence_rating else 0
    confidence_pct = confidence * 20
    actual_score = res.overall_score
    gap = confidence_pct - actual_score
    # 🔥 EXPLAINABLE AI LOGIC

    explanation = []

    # Confidence vs reality
    if gap > 20:
        explanation.append("You overestimated your skills. Focus on fundamentals.")
    elif gap < -20:
        explanation.append("You underestimated yourself. You have stronger skills than expected.")
    else:
        explanation.append("Your self-assessment is accurate. Good awareness!")

    # Score explanation
    if actual_score < 40:
        explanation.append("Your fundamentals are weak. Start from basics.")
    elif actual_score < 70:
        explanation.append("You have intermediate knowledge but need improvement.")
    else:
        explanation.append("You have strong understanding. Focus on advanced topics.")

    # Skill gaps
    if weak_skills:
        explanation.append(f"You need to improve: {', '.join(weak_skills[:3])}")

    if missing_skills:
        explanation.append(f"You are missing key skills: {', '.join(missing_skills[:3])}")

    # 🧠 DOMAIN EXPLANATION (CORRECT PLACE)

    domain_explanations = {}

    for domain in top_domains:
        reasons = []

        score = domain_scores.get(domain, 0)

        # Strong skills
        if strong_skills:
            reasons.append(f"Strong in {', '.join(strong_skills[:2])}")

        # Weak skills
        if weak_skills:
            reasons.append(f"Needs improvement in {', '.join(weak_skills[:2])}")

        # Score-based reasoning
        if score >= 70:
            reasons.append("High performance in this domain")
        elif score >= 50:
            reasons.append("Moderate understanding with scope to improve")
        else:
            reasons.append("Good opportunity to grow in this domain")

        domain_explanations[domain] = reasons
    return render_template('result.html',
                           result=res,
                           domain_scores=domain_scores,
                           strong_skills=strong_skills,
                           weak_skills=weak_skills,
                           missing_skills=missing_skills,
                           top_domains=top_domains,
                           recommendations=recommendations,
                           confidence=confidence_pct,
                           actual_score=actual_score,
                           gap=gap,
                           confidence_rating=confidence,explanation=explanation,domain_explanations=domain_explanations )


# ── SKILL GAP ─────────────────────────────────────────────────────────────────
@main_bp.route('/skillgap')
@login_required
def skill_gap():
    skill_names = [us.skill.name for us in
                   UserSkill.query.filter_by(user_id=current_user.id).all()]

    if not skill_names:
        flash('Add your skills first.', 'error')
        return redirect(url_for('main.skills'))

    recs = get_recommendations(skill_names, top_n=3)
    top_domains = [r["domain"] for r in recs]
    
    

    domain_name = request.args.get('domain', top_domains[0] if top_domains else None)
    if not domain_name:
        flash('No domain available.', 'error')
        return redirect(url_for('main.dashboard'))

    gap = analyze_skill_gap(skill_names, domain_name)
    all_domains = [d.name for d in Domain.query.order_by(Domain.name).all()]

    return render_template('skill_gap.html',
                           gap=gap,
                           domain_name=domain_name,
                           top_domains=top_domains,
                           all_domains=all_domains,
                           recs=recs)


# ── ROADMAP ───────────────────────────────────────────────────────────────────
@main_bp.route('/roadmap', methods=['GET', 'POST'])
@login_required
def roadmap():
    skill_names = [us.skill.name for us in
                   UserSkill.query.filter_by(user_id=current_user.id).all()]

    if not skill_names:
        flash('Add your skills first.', 'error')
        return redirect(url_for('main.skills'))

    recs = get_recommendations(skill_names, top_n=5)
    top_domains = [r["domain"] for r in recs]

    selected_domain = request.args.get('domain', top_domains[0] if top_domains else None)

    if request.method == 'POST':
        selected_domain = request.form.get('domain')

    if not selected_domain:
        flash('No domain available.', 'error')
        return redirect(url_for('main.dashboard'))

    # Check for existing or generate new
    domain_obj = Domain.query.filter_by(name=selected_domain).first() 
    existing_roadmap = None
    if domain_obj:
        existing_roadmap = Roadmap.query.filter_by(
            user_id=current_user.id, domain_id=domain_obj.id).first()

    if request.method == 'POST' or not existing_roadmap:
        gap = analyze_skill_gap(skill_names, selected_domain)
        missing = gap.get("missing_skills", [])
        weak = []
        latest = Result.query.filter_by(user_id=current_user.id)\
            .order_by(Result.created_at.desc()).first()
        if latest:
            weak = json.loads(latest.weak_skills)

        rm = generate_roadmap(current_user.id, selected_domain, missing, weak)
        existing_roadmap = rm

    phases = json.loads(existing_roadmap.phases) if existing_roadmap else []
    overall_pct = sum(p.get("completion_pct", 0) for p in phases) / len(phases) if phases else 0
    
    # 🔥 RESOURCE INTEGRATION - BOTH SKILL & DOMAIN LEVEL
    from collections import defaultdict
    
    # Get domain object for domain-level resources
    domain_obj = Domain.query.filter_by(name=selected_domain).first()
    
    # Fetch domain-level resources (general learning)
    domain_resources = []
    try:
        if domain_obj:
            d_resources = BuddyResource.query.filter_by(
                domain_id=domain_obj.id
            ).limit(5).all()
            
            for r in d_resources:
                domain_resources.append({
                    "title": r.title,
                    "url": r.url,
                    "platform": r.platform,
                    "level": r.level,
                    "is_free": r.is_free,
                    "kind": r.kind
                })
    except Exception as e:
        print("Domain resource error:", e)
        domain_resources = []
    
    # Attach domain resources to each phase
    for phase in phases:
        phase["domain_resources"] = domain_resources
        
        # Also attach skill-level resources to each phase
        skills = phase.get("skills", [])
        skill_resources = defaultdict(list)
        
        # 🔥 IMPROVED MATCHING: Fetch all resources first, then do flexible matching
        all_resources = BuddyResource.query.all()
        
        for skill_name in skills:
            try:
                print(f"[SKILL RESOURCE] Matching skill: {skill_name}")
                
                # ✅ Flexible bidirectional matching
                for r in all_resources:
                    if r.skill:
                        db_skill = r.skill.name.lower() if r.skill else ""
                        skill_check = skill_name.lower().strip()
                        
                        # Match if either contains the other
                        if any(word in db_skill for word in skill_check.split()):
                            skill_resources[skill_name].append({
                                "title": r.title,
                                "url": r.url,
                                "platform": r.platform,
                                "level": r.level,
                                "is_free": r.is_free,
                                "kind": r.kind
                            })
                            print(f"  ✅ Matched: {skill_name} → {r.skill.name}")
                
                # 🔥 FALLBACK: If no resources found for this skill, use domain resources
                if not skill_resources[skill_name]:
                    print(f"  ❌ No direct match for {skill_name}, using domain resources fallback")
                    skill_resources[skill_name] = domain_resources
                
                print(f"[SKILL RESOURCE] {skill_name}: {len(skill_resources[skill_name])} resources")
                
            except Exception as e:
                print(f"Skill resource error for {skill_name}: {e}")
                # Fallback to domain resources
                skill_resources[skill_name] = domain_resources
        
        phase["resources"] = dict(skill_resources)
    return render_template('roadmap.html',
                           roadmap=existing_roadmap,
                           phases=phases,
                           domain_name=selected_domain,
                           top_domains=top_domains,
                           overall_pct=round(overall_pct, 1),
                           all_domains=[d.name for d in Domain.query.order_by(Domain.name).all()])


@main_bp.route('/roadmap/update_phase', methods=['POST'])
@login_required
def update_roadmap_phase():
    data = request.get_json()
    roadmap_id = data.get('roadmap_id')
    phase_index = data.get('phase_index')
    completion_pct = data.get('completion_pct', 0)

    try:
        rm = update_phase_completion(roadmap_id, phase_index, completion_pct, current_user.id)
        phases = json.loads(rm.phases)
        overall = sum(p.get("completion_pct", 0) for p in phases) / len(phases) if phases else 0
        return jsonify({"success": True, "overall_pct": round(overall, 1)})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400


# ── PROGRESS ──────────────────────────────────────────────────────────────────
@main_bp.route('/progress')
@login_required
def progress():
    results = Result.query.filter_by(user_id=current_user.id)\
        .order_by(Result.created_at.asc()).all()

    score_history = []
    for r in results:
        score_history.append({
            "date": r.created_at.strftime("%b %d, %Y"),
            "score": r.overall_score,
            "domains": json.loads(r.top_domains)[:2]
        })

    roadmaps = Roadmap.query.filter_by(user_id=current_user.id).all()
    roadmap_progress = []
    for rm in roadmaps:
        phases = json.loads(rm.phases)
        overall = sum(p.get("completion_pct", 0) for p in phases) / len(phases) if phases else 0
        roadmap_progress.append({
            "domain": rm.domain.name,
            "overall_pct": round(overall, 1),
            "phases_completed": sum(1 for p in phases if p.get("completed")),
            "total_phases": len(phases)
        })

    # Best/latest stats
    latest = results[-1] if results else None
    best = max(results, key=lambda r: r.overall_score) if results else None

    return render_template('progress.html',
                           score_history=score_history,
                           roadmap_progress=roadmap_progress,
                           latest=latest,
                           best=best,
                           total_assessments=len(results))


# ── API ENDPOINTS ─────────────────────────────────────────────────────────────
@main_bp.route('/api/recommendations')
@login_required
def api_recommendations():
    skill_names = [us.skill.name for us in
                   UserSkill.query.filter_by(user_id=current_user.id).all()]
    recs = get_recommendations(skill_names, top_n=5) if skill_names else []
    return jsonify(recs)


@main_bp.route('/api/skills/search')
@login_required
def api_skill_search():

    q = request.args.get('q', '').lower()
    
    skills = Skill.query.filter(Skill.name.ilike(f'%{q}%')).limit(10).all()
    
    return jsonify([
        {"id": s.id, "name": s.name, "category": s.category}
        for s in skills
    ])