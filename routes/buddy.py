"""
routes/buddy.py — CareerBuddy AI chatbot routes
"""
import json
import traceback
from flask import Blueprint, render_template, request, jsonify, redirect, url_for
from flask import session as flask_session
from flask_login import login_required, current_user
from models import db, BuddySession, Question, Domain, BuddyResource, Roadmap
from services.chatbot.buddy_engine import (
    process_message, start_session,
    PHASE_DONE, PHASE_CONFIDENCE, PHASE_TEST
)

buddy_bp = Blueprint('buddy', __name__, url_prefix='/buddy')


def _get_career_state() -> dict:
    """Return the single canonical career_state from session."""
    if "career_state" not in flask_session:
        flask_session["career_state"] = {
            "skills": [], "domain": None, "confidence_rating": None,
            "test_score": None, "phase": "chat", "assessment_done": False,
            "chat_history": []
        }
    return flask_session["career_state"]


@buddy_bp.route('/')
@login_required
def index():
    active = BuddySession.query.filter_by(
        user_id=current_user.id
    ).filter(BuddySession.phase != PHASE_DONE).order_by(BuddySession.updated_at.desc()).first()

    past = BuddySession.query.filter_by(
        user_id=current_user.id, phase=PHASE_DONE
    ).order_by(BuddySession.updated_at.desc()).limit(5).all()

    return render_template('buddy/chat.html', active_session=active, past_sessions=past)


@buddy_bp.route('/start', methods=['POST'])
@login_required
def start():
    session_obj, _ = start_session(current_user.id)
    # Use current_user.name — never override
    user_name = current_user.name or current_user.email.split('@')[0]
    greeting  = f"Hi {user_name}! 👋 I'm CareerBuddy — let's explore your career path together!"

    return jsonify({
        "session_id": session_obj.id,
        "reply":      greeting,
        "phase":      session_obj.phase
    })


@buddy_bp.route('/message', methods=['POST'])
@login_required
def message():
    data       = request.get_json()
    session_id = data.get('session_id')
    text       = data.get('text', '').strip()

    if not text:
        return jsonify({"error": "Empty message"}), 400

    session = BuddySession.query.filter_by(
        id=session_id, user_id=current_user.id
    ).first()

    if not session:
        return jsonify({"error": "Session not found"}), 404

    if session.phase == PHASE_DONE:
        return jsonify({
            "reply": "This session is complete! Start a new one to explore more career paths. 🚀",
            "phase": PHASE_DONE, "extra": {}
        })

    result = process_message(session, text)

    # Sync skills to global state (additive only)
    state     = _get_career_state()
    new_skills = result.get("extracted_skills", [])
    state["skills"] = list(set(state.get("skills", []) + new_skills))
    flask_session["career_state"] = state
    flask_session.modified = True

    return jsonify(result)


@buddy_bp.route('/session-data/<int:session_id>')
@login_required
def session_data(session_id):
    session = BuddySession.query.filter_by(
        id=session_id, user_id=current_user.id
    ).first()

    if not session:
        return jsonify({"error": "Session not found"}), 404

    return jsonify({
        "extracted_skills": json.loads(session.extracted_skills or '[]'),
        "phase":            session.phase,
        "chosen_domain":    session.chosen_domain,
        "conversation":     json.loads(session.chat_history or '[]'),
        "global_state":     flask_session.get("career_state", {})
    })


@buddy_bp.route('/assessment/<int:session_id>')
@login_required
def assessment(session_id):
    """Render assessment page for CareerBuddy session"""
    print(f"\n[ASSESSMENT] Loading assessment for session {session_id}")
    
    session = BuddySession.query.filter_by(
        id=session_id, user_id=current_user.id
    ).first_or_404()
    
    print(f"[ASSESSMENT] Session found: phase={session.phase}, domain={session.chosen_domain}")

    q_ids = json.loads(session.test_question_ids or '[]')
    print(f"[ASSESSMENT] Question IDs in session: {q_ids}")
    
    questions = Question.query.filter(Question.id.in_(q_ids)).all()
    print(f"[ASSESSMENT] Questions loaded: {len(questions)}")
    
    q_map = {q.id: q for q in questions}
    ordered = [q_map[qid] for qid in q_ids if qid in q_map]
    
    print(f"[ASSESSMENT] Questions ordered: {[q.id for q in ordered]}")

    return render_template('buddy/assessment.html',
                          session=session,
                          questions=ordered,
                          session_id=session_id,
                          domain=session.chosen_domain)


@buddy_bp.route('/assessment/<int:session_id>/submit', methods=['POST'])
@login_required
def submit_assessment(session_id):
    """Submit assessment answers for buddy session"""
    print(f"\n[SUBMIT] Starting assessment submission for session {session_id}")
    try:
        session = BuddySession.query.filter_by(
            id=session_id, user_id=current_user.id
        ).first_or_404()
        print(f"[SUBMIT] Session found: {session.id}, Phase: {session.phase}")

        # Collect answers from form
        answers = {}
        print(f"[SUBMIT] Form data keys: {list(request.form.keys())}")
        
        for key, value in request.form.items():
            if key.startswith('q_'):
                try:
                    question_id = int(key.split('_')[1])
                    answers[question_id] = value
                    print(f"[SUBMIT]   Question {question_id}: Answer '{value}'")
                except (ValueError, IndexError) as e:
                    print(f"[SUBMIT]   ERROR parsing key '{key}': {e}")
                    continue

        print(f"[SUBMIT] Total answers collected: {len(answers)}")
        
        # Save answers to session
        session.test_answers = json.dumps(answers)
        
        # Score the answers
        q_ids = json.loads(session.test_question_ids or '[]')
        print(f"[SUBMIT] Questions in session: {q_ids}")
        
        if not q_ids:
            print("[SUBMIT] ERROR: No questions found in session")
            return jsonify({"error": "No questions found in session"}), 400
            
        questions = {q.id: q for q in Question.query.filter(Question.id.in_(q_ids)).all()}
        print(f"[SUBMIT] Questions loaded from DB: {len(questions)}")

        correct = 0
        domain_correct = {}
        domain_total = {}

        for qid, user_ans in answers.items():
            q = questions.get(qid)
            if not q:
                print(f"[SUBMIT]   WARNING: Question {qid} not found in loaded questions")
                continue
            
            # Ensure domain exists
            if not q.domain:
                print(f"[SUBMIT]   WARNING: Question {qid} has no domain")
                continue
            
            dn = q.domain.name
            domain_total[dn] = domain_total.get(dn, 0) + 1
            
            # Check if answer matches correct option (single letter)
            is_correct = str(user_ans).lower() == str(q.correct_option).lower()
            print(f"[SUBMIT]   Q{qid} ({dn}): User='{user_ans}' vs Correct='{q.correct_option}' → {is_correct}")
            
            if is_correct:
                correct += 1
                domain_correct[dn] = domain_correct.get(dn, 0) + 1

        total = len(q_ids)
        score = round((correct / total) * 100, 1) if total > 0 else 0
        
        # Calculate domain scores
        domain_scores = {}
        for dn in domain_total:
            if domain_total[dn] > 0:
                domain_scores[dn] = round(domain_correct.get(dn, 0) / domain_total[dn] * 100, 1)

        print(f"[SUBMIT] Score: {correct}/{total} = {score}%")
        print(f"[SUBMIT] Domain scores: {domain_scores}")

        session.test_score = score
        session.test_domain_scores = json.dumps(domain_scores)
        session.phase = 'reality_check'
        
        db.session.commit()
        print(f"[SUBMIT] Session committed successfully")

        # Redirect to result page
        return redirect(url_for('buddy.result', session_id=session.id))
        
    except Exception as e:
        print(f"[SUBMIT] ERROR: {str(e)}")
        print(f"[SUBMIT] Traceback: {traceback.format_exc()}")
        return jsonify({"error": f"Failed to submit assessment: {str(e)}"}), 500


@buddy_bp.route('/questions/<int:session_id>')
@login_required
def get_questions(session_id):
    session = BuddySession.query.filter_by(
        id=session_id, user_id=current_user.id
    ).first_or_404()

    q_ids     = json.loads(session.test_question_ids or '[]')
    questions = Question.query.filter(Question.id.in_(q_ids)).all()
    q_map     = {q.id: q for q in questions}
    ordered   = [q_map[qid] for qid in q_ids if qid in q_map]

    return jsonify([{
        "id":   q.id,
        "text": q.text,
        "options": {
            "a": q.option_a, "b": q.option_b,
            "c": q.option_c, "d": q.option_d
        },
        "difficulty": q.difficulty
    } for q in ordered])


@buddy_bp.route('/result/<int:session_id>')
@login_required
def result(session_id):
    session = BuddySession.query.filter_by(
        id=session_id, user_id=current_user.id
    ).first_or_404()

    reality = json.loads(session.reality_summary or '{}')
    roadmap = Roadmap.query.get(session.roadmap_id) if session.roadmap_id else None
    phases  = json.loads(roadmap.phases) if roadmap else []

    # Domain from session ONLY
    domain    = session.chosen_domain or ''
    resources = BuddyResource.query.join(Domain).filter(
        Domain.name == domain
    ).order_by(BuddyResource.is_free.desc(), BuddyResource.level).limit(20).all()

    # Group resources by skill for display
    resources_by_skill = {}
    for r in resources:
        skill_name = r.skill.name if r.skill else "General Resources"
        if skill_name not in resources_by_skill:
            resources_by_skill[skill_name] = []
        resources_by_skill[skill_name].append(r)

    self_ratings  = json.loads(session.self_ratings or '{}')
    self_pct      = self_ratings.get(domain, 3) * 20
    test_score    = session.test_score or 0
    domain_scores = json.loads(session.test_domain_scores or '{}')

    # Reality check computation
    gap = self_pct - test_score
    if gap <= -10:
        insight = "over"      # scored better than expected
    elif gap >= 10:
        insight = "under"     # scored worse than expected
    else:
        insight = "accurate"  # roughly accurate

    return render_template('buddy/result.html',
                           session=session,
                           reality=reality,
                           roadmap=roadmap,
                           phases=phases,
                           domain=domain,
                           resources=resources,
                           resources_by_skill=resources_by_skill,
                           self_pct=self_pct,
                           test_score=test_score,
                           domain_scores=domain_scores,
                           self_ratings=self_ratings,
                           insight=insight)


@buddy_bp.route('/history')
@login_required
def history():
    sessions = BuddySession.query.filter_by(
        user_id=current_user.id
    ).order_by(BuddySession.updated_at.desc()).all()
    return render_template('buddy/history.html', sessions=sessions)


@buddy_bp.route('/roadmap_progress', methods=['POST'])
@login_required
def roadmap_progress():
    data        = request.get_json()
    roadmap_id  = data.get('roadmap_id')
    phase_index = data.get('phase_index')
    completion  = data.get('completion_pct', 0)

    from services.roadmap_service import update_phase_completion
    try:
        rm      = update_phase_completion(roadmap_id, phase_index, completion, current_user.id)
        phases  = json.loads(rm.phases)
        overall = sum(p.get('completion_pct', 0) for p in phases) / len(phases)
        return jsonify({"success": True, "overall_pct": round(overall, 1)})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400


@buddy_bp.route('/reset', methods=['POST'])
@login_required
def reset():
    """Reset only chat session — keep user logged in."""
    # Clear chat-related state only (DO NOT touch authentication)
    if "career_state" in flask_session:
        del flask_session["career_state"]
    if "conversation" in flask_session:
        del flask_session["conversation"]
    flask_session.modified = True
    
    # Optional: Delete user's chat session records
    try:
        BuddySession.query.filter_by(user_id=current_user.id).delete()
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        # Log error but don't fail the reset
        print(f"Warning: Failed to delete buddy sessions: {e}")
    
    return jsonify({"success": True})

