"""
services/chatbot/buddy_engine.py
CareerBuddy AI — Conversational engine that extracts skills/interests,
suggests 5 domains, conducts test, reality-check, and generates roadmap.
"""
import json, re, random
from datetime import datetime
from flask import session as flask_session
from models import db, BuddySession, Domain, Skill, SkillDomainMap, Question
from utils.skill_normalizer import normalize_skills
from services.recommender import get_recommendations

# ─── Conversation phases ──────────────────────────────────────────────────────
PHASE_CHAT          = 'chat'
PHASE_DOMAIN_SELECT = 'domain_select'
PHASE_CONFIDENCE    = 'confidence'
PHASE_TEST          = 'test'
PHASE_REALITY_CHECK = 'reality_check'
PHASE_ROADMAP       = 'roadmap'
PHASE_DONE          = 'done'

# ─── Skill → Domain canonical mapping ────────────────────────────────────────
SKILL_DOMAIN_MAP = {
    "html": "Frontend Development", "css": "Frontend Development",
    "html/css": "Frontend Development", "javascript": "Frontend Development",
    "react": "Frontend Development", "vue": "Frontend Development",
    "angular": "Frontend Development", "web development": "Frontend Development",
    "frontend": "Frontend Development", "web design": "Frontend Development",
    "typescript": "Frontend Development",
    "django": "Backend Development", "flask": "Backend Development",
    "fastapi": "Backend Development", "node.js": "Backend Development",
    "nodejs": "Backend Development", "spring boot": "Backend Development",
    "rest api": "Backend Development", "rest apis": "Backend Development",
    "backend": "Backend Development", "golang": "Backend Development",
    "full stack": "Full Stack Development", "fullstack": "Full Stack Development",
    "mern": "Full Stack Development", "mean": "Full Stack Development",
    "python": "Data Science", "data science": "Data Science",
    "pandas": "Data Science", "numpy": "Data Science", "statistics": "Data Science",
    "machine learning": "Machine Learning Engineering", "ml": "Machine Learning Engineering",
    "scikit-learn": "Machine Learning Engineering", "sklearn": "Machine Learning Engineering",
    "deep learning": "AI / Deep Learning", "neural": "AI / Deep Learning",
    "tensorflow": "AI / Deep Learning", "pytorch": "AI / Deep Learning",
    "keras": "AI / Deep Learning",
    "nlp": "NLP Engineering", "natural language processing": "NLP Engineering",
    "transformers": "NLP Engineering",
    "computer vision": "Computer Vision", "opencv": "Computer Vision",
    "sql": "Data Analytics", "tableau": "Data Analytics", "power bi": "Data Analytics",
    "excel": "Data Analytics", "data analytics": "Data Analytics",
    "docker": "DevOps Engineering", "kubernetes": "DevOps Engineering",
    "ci/cd": "DevOps Engineering", "devops": "DevOps Engineering",
    "linux": "DevOps Engineering", "bash": "DevOps Engineering",
    "aws": "Cloud Engineering", "azure": "Cloud Engineering",
    "gcp": "Cloud Engineering", "terraform": "Cloud Engineering",
    "cybersecurity": "Cybersecurity", "security": "Cybersecurity",
    "ethical hacking": "Cybersecurity", "penetration testing": "Cybersecurity",
    "flutter": "Mobile App Development", "react native": "Mobile App Development",
    "android": "Mobile App Development", "ios": "Mobile App Development",
    "mobile": "Mobile App Development", "dart": "Mobile App Development",
    "data structures": "Software Engineering", "algorithms": "Software Engineering",
    "dsa": "Software Engineering", "system design": "Software Engineering",
    "design patterns": "Software Engineering", "c++": "Software Engineering",
}

STAGE_QUESTIONS = [
    "Nice to meet you, {name}! 🙌\n\nTell me — **what do you genuinely enjoy doing?** It could be solving puzzles, building things, designing, writing, helping people, working with data — anything at all! Don't overthink it.",
    "Love that! 🔥\n\nHave you ever **built, coded, designed, or worked on anything** — even as a hobby or a small project? Like a website, a script, an app, a game, a spreadsheet, a video — anything?",
    "That's great to hear! 💡\n\nWhat **tools, technologies, or subjects** have you worked with or studied? For example: Python, Excel, HTML, CSS, JavaScript, React, databases, AWS, Figma — anything you've touched?",
    "Awesome! 💪\n\nIn the world of tech, **what kind of work excites you most?** For example:\n• 🤖 Making machines learn and predict things\n• 🌐 Building websites and apps people use\n• 🔐 Protecting systems from hackers\n• 📊 Analysing data to find insights\n• ☁️ Managing cloud infrastructure\n• 📱 Building mobile apps\n\nOr something else entirely?",
    "Perfect! Almost done 🎯\n\nWhat's your **career goal or dream role**? For example: 'I want to become a frontend developer', 'I want to work at a product company', or even 'I'm not sure yet — that's why I'm here!' — all totally valid!",
]

TRANSITION_TO_DOMAINS = """
Amazing — I've learned a lot about you! 🧠✨

Based on your interests in **{interests}** and your skills with **{skills}**, I've analysed {domain_count} career domains and picked your **top 5 best-fit paths**.

Here they are — take a look and **pick the one you'd like to pursue** 👇
"""

TRANSITION_TO_CONFIDENCE = """
Great choice! **{domain}** is an excellent fit for you 🎉

Before we test your knowledge, I'd love to know — **how confident are you in {domain} right now?**

Please rate yourself from **1 to 5 stars** using the rating widget below 👇
• ⭐ 1 = Complete beginner
• ⭐⭐ 2 = Some exposure
• ⭐⭐⭐ 3 = Decent foundation
• ⭐⭐⭐⭐ 4 = Fairly confident
• ⭐⭐⭐⭐⭐ 5 = Very confident
"""

TRANSITION_TO_ASSESSMENT = """
Perfect! You rated your confidence as **{rating}/5** — {rating_comment}

**🎯 Next Step: Skill Assessment**

Now let's do a quick **knowledge check** to see where you truly stand. This helps me build your personalised roadmap and identify exactly what to focus on.

📊 **{q_count} quick questions** · Mix of easy, medium, and hard
⏱️ **~{minutes} minutes** to complete
✨ No pass/fail — just understanding your starting point

**Ready?** Click the button below to start your assessment! 🚀"""

REALITY_CHECK_INTRO = """
Test complete! Here's your **Reality Check** 🎯

You scored **{score}%** on the {domain} assessment.
Your self-confidence was **{self_rating}/5** ({self_pct}%).

{gap_comment}

Let me break down exactly where you stand and what to do next 👇
"""

RATING_COMMENTS = {
    1: "you're just getting started — that's completely fine, everyone starts somewhere!",
    2: "you have some exposure but there's plenty to learn — exciting!",
    3: "you have a decent foundation to build on.",
    4: "you're quite confident — let's verify that with the test!",
    5: "you're very confident — let's see how you do!"
}

INTEREST_KEYWORDS = {
    "Data Science":             ["data","statistics","analysis","excel","numbers","insights","analytics","csv","research","math","sql","tableau","visualization"],
    "Machine Learning Engineering": ["ml","machine learning","ai","prediction","model","algorithm","scikit","xgboost","deploy","mlops","pipeline","sklearn"],
    "AI / Deep Learning":       ["deep learning","neural","tensorflow","pytorch","ai","keras","nlp","computer vision","gpt","bert","llm","generative","artificial intelligence"],
    "NLP Engineering":          ["nlp","text","language","chatbot","sentiment","bert","transformer","translation","speech","natural language","gpt","llm"],
    "Computer Vision":          ["image","vision","opencv","detection","recognition","camera","photo","video","yolo","cnn","segmentation"],
    "Data Analytics":           ["excel","powerbi","tableau","dashboard","report","kpi","business intelligence","metric","visualization","spreadsheet","analytics"],
    "Analytics Engineering":    ["dbt","pipeline","etl","warehouse","bigquery","snowflake","airflow","spark","data engineering"],
    "Backend Development":      ["api","server","backend","database","flask","django","fastapi","node","java","spring","rest","microservice","postgresql","mongodb"],
    "Frontend Development":     ["website","ui","html","css","javascript","react","vue","angular","design","user interface","frontend","responsive","web"],
    "Full Stack Development":   ["full stack","fullstack","web app","end to end","both frontend backend","webapp"],
    "DevOps Engineering":       ["devops","docker","kubernetes","ci/cd","deployment","automation","jenkins","github actions","linux","bash","infrastructure"],
    "Cloud Engineering":        ["cloud","aws","azure","gcp","terraform","serverless","s3","ec2","lambda","infrastructure","iaas","paas"],
    "Cybersecurity":            ["security","hacking","ethical hacking","penetration","ctf","network security","cryptography","owasp","firewall","malware","infosec"],
    "Mobile App Development":   ["mobile","android","ios","flutter","react native","app","swift","kotlin","play store","app store","dart"],
    "Software Engineering":     ["software","coding","programming","algorithm","data structure","oop","design pattern","system design","java","c++","problem solving","dsa"],
    "QA / Testing":             ["testing","qa","quality","automation","selenium","pytest","jest","bug","test case","manual testing"],
    "Product Engineering":      ["product","agile","scrum","roadmap","feature","user story","pm","product manager","sprint","stakeholder","mvp"],
}


def infer_domain_from_skills(skills: list, interest_text: str) -> str:
    """Infer dominant domain from skills list + interest text."""
    votes = {}
    text_lower = (interest_text + " " + " ".join(skills)).lower()
    for skill in skills:
        skill_lower = skill.lower().strip()
        for key, domain in SKILL_DOMAIN_MAP.items():
            if key in skill_lower or skill_lower in key:
                votes[domain] = votes.get(domain, 0) + 2
    for domain, keywords in INTEREST_KEYWORDS.items():
        for kw in keywords:
            if kw in text_lower:
                votes[domain] = votes.get(domain, 0) + 1
    if not votes:
        return None
    return max(votes, key=lambda d: votes[d])


def score_interests_against_domains(text_blob: str) -> dict:
    text_lower = text_blob.lower()
    scores = {}
    for domain, keywords in INTEREST_KEYWORDS.items():
        score = sum(1 for kw in keywords if kw in text_lower)
        if score > 0:
            scores[domain] = score
    return scores


def extract_skills_from_text(text: str) -> list:
    parts = re.split(r'[,\n;/|•\-–—]', text)
    parts += text.split(' and ')
    parts += text.split(' & ')
    candidates = [p.strip() for p in parts if 2 < len(p.strip()) < 50]
    return normalize_skills(candidates)


def get_top_5_domains(skill_names: list, interest_text: str) -> list:
    ml_recs = get_recommendations(skill_names, top_n=17) if skill_names else []
    ml_map  = {r['domain']: r['confidence'] for r in ml_recs}
    int_scores = score_interests_against_domains(interest_text)
    max_int = max(int_scores.values()) if int_scores else 1
    all_domains = set(list(ml_map.keys()) + list(int_scores.keys()))
    blended = {}
    for d in all_domains:
        ml  = ml_map.get(d, 0.0)
        int_= int_scores.get(d, 0) / max_int if max_int else 0
        blended[d] = round(0.5 * ml + 0.5 * int_, 4)
    sorted_domains = sorted(blended.items(), key=lambda x: x[1], reverse=True)
    top5 = [{"domain": d, "score": s} for d, s in sorted_domains[:5]]
    defaults = ["Software Engineering", "Data Science", "Backend Development",
                "Full Stack Development", "Data Analytics"]
    existing = {t["domain"] for t in top5}
    for d in defaults:
        if len(top5) >= 5:
            break
        if d not in existing:
            top5.append({"domain": d, "score": 0.1})
    return top5[:5]


def _get_or_init_career_state() -> dict:
    if "career_state" not in flask_session:
        flask_session["career_state"] = {
            "skills": [],
            "domain": None,
            "confidence_rating": None,
            "test_score": None,
            "phase": "chat",
            "assessment_done": False,
            "chat_history": []
        }
    return flask_session["career_state"]


def _save_career_state(state: dict):
    flask_session["career_state"] = state
    flask_session.modified = True


def process_message(session: BuddySession, user_text: str) -> dict:
    history   = json.loads(session.chat_history or '[]')
    skills    = json.loads(session.extracted_skills or '[]')
    interests = json.loads(session.extracted_interests or '[]')

    history.append({"role": "user", "text": user_text,
                    "ts": datetime.utcnow().isoformat()})

    reply  = ""
    extra  = {}
    phase  = session.phase
    state  = _get_or_init_career_state()

    # ── PHASE: chat ───────────────────────────────────────────────────────────
    if phase == PHASE_CHAT:
        user_turns = [h for h in history if h['role'] == 'user']
        turn = len(user_turns)

        if turn == 1:
            user_name = session.user.name
            reply = STAGE_QUESTIONS[0].replace("{name}", user_name)
        elif turn == 2:
            interests.append(user_text)
            skills = list(set(skills + extract_skills_from_text(user_text)))
            reply = STAGE_QUESTIONS[1]
        elif turn == 3:
            interests.append(user_text)
            skills = list(set(skills + extract_skills_from_text(user_text)))
            reply = STAGE_QUESTIONS[2]
        elif turn == 4:
            skills = list(set(skills + extract_skills_from_text(user_text)))
            reply = STAGE_QUESTIONS[3]
        elif turn == 5:
            interests.append(user_text)
            skills = list(set(skills + extract_skills_from_text(user_text)))
            reply = STAGE_QUESTIONS[4]
        elif turn >= 6:
            interests.append(user_text)
            skills = list(set(skills + extract_skills_from_text(user_text)))

            interest_blob = " ".join(interests)
            top5 = get_top_5_domains(skills, interest_blob)
            session.suggested_domains = json.dumps([t["domain"] for t in top5])

            inferred = infer_domain_from_skills(skills, interest_blob)

            from models import UserSkill, Skill as SkillModel
            UserSkill.query.filter_by(user_id=session.user_id).delete()
            for sname in skills:
                sk = SkillModel.query.filter_by(name=sname).first()
                if sk:
                    db.session.add(UserSkill(user_id=session.user_id, skill_id=sk.id))

            skill_display    = ", ".join(skills[:5]) if skills else "your enthusiasm"
            interest_parts   = [t[:40].strip() for t in interests[:3] if t[:40].strip()]
            interest_display = ", ".join(interest_parts) if interest_parts else "your described interests"

            reply = TRANSITION_TO_DOMAINS.format(
                interests=interest_display, skills=skill_display, domain_count=17
            )
            phase = PHASE_DOMAIN_SELECT
            extra = {"domains": [d["domain"] for d in top5], "inferred_domain": inferred}
            state["skills"]  = list(set(state.get("skills", []) + skills))
            state["phase"]   = PHASE_DOMAIN_SELECT

    # ── PHASE: domain_select ──────────────────────────────────────────────────
    elif phase == PHASE_DOMAIN_SELECT:
        chosen = user_text.strip()
        if not chosen:
            reply = "Please select one of the 5 domains above! 🎯"
        else:
            # SINGLE SOURCE OF TRUTH — only session["career_state"]["domain"]
            session.chosen_domain = chosen
            state["domain"]  = chosen
            state["phase"]   = PHASE_CONFIDENCE
            reply = TRANSITION_TO_CONFIDENCE.format(domain=chosen)
            phase = PHASE_CONFIDENCE
            extra = {"domain": chosen, "show_confidence_widget": True}

    # ── PHASE: confidence ─────────────────────────────────────────────────────
    elif phase == PHASE_CONFIDENCE:
        rating = 3
        stars_found = re.findall(r'[1-5]', user_text)
        if stars_found:
            rating = int(stars_found[0])
        elif "★" in user_text or "⭐" in user_text:
            rating = max(1, min(5, user_text.count("★") + user_text.count("⭐")))

        # Domain comes ONLY from session (set in domain_select phase)
        chosen = session.chosen_domain or state.get("domain", "")

        ratings = json.loads(session.self_ratings or '{}')
        ratings[chosen] = rating
        session.self_ratings = json.dumps(ratings)

        # Save to single global state
        state["confidence_rating"] = rating
        state["domain"] = chosen  # Ensure domain is saved in session
        state["phase"] = PHASE_TEST

        # Generate questions for CORRECT domain ONLY
        domain_obj = Domain.query.filter_by(name=chosen).first()
        q_ids = []
        if domain_obj:
            qs = Question.query.filter_by(domain_id=domain_obj.id).all()
            random.shuffle(qs)
            q_ids = [q.id for q in qs[:15]]

        session.test_question_ids = json.dumps(q_ids)

        rating_comment = RATING_COMMENTS.get(rating, "let's see where you stand!")
        minutes = max(5, len(q_ids))

        reply = TRANSITION_TO_ASSESSMENT.format(
            rating=rating, rating_comment=rating_comment,
            q_count=len(q_ids), minutes=minutes
        )
        phase = PHASE_TEST
        extra = {
            "question_ids": q_ids,
            "domain": chosen,
            "rating": rating,
            "cta": "start_assessment",
            "redirect": f"/buddy/assessment/{session.id}",
            "session_id": session.id
        }
        
        # DEBUG LOGGING
        print(f"[CONFIDENCE PHASE] Sending redirect: {extra['redirect']}")
        print(f"[CONFIDENCE PHASE] Domain: {chosen}, Session ID: {session.id}")
        print(f"[CONFIDENCE PHASE] Extra data: {extra}")

        _save_career_state(state)

    # ── PHASE: test ───────────────────────────────────────────────────────────
    elif phase == PHASE_TEST:
        try:
            answers = json.loads(user_text)
        except Exception:
            answers = {}

        session.test_answers = json.dumps(answers)
        q_ids     = json.loads(session.test_question_ids or '[]')
        questions = {q.id: q for q in Question.query.filter(Question.id.in_(q_ids)).all()}

        correct = 0
        domain_correct = {}
        domain_total   = {}
        strong_ids     = []
        weak_ids       = []

        for qid_str, user_ans in answers.items():
            q = questions.get(int(qid_str))
            if not q:
                continue
            dn = q.domain.name
            domain_total[dn] = domain_total.get(dn, 0) + 1
            if user_ans == q.correct_option:
                correct += 1
                domain_correct[dn] = domain_correct.get(dn, 0) + 1
                if q.skill_id:
                    strong_ids.append(q.skill_id)
            else:
                if q.skill_id:
                    weak_ids.append(q.skill_id)

        total  = len(q_ids)
        score  = round((correct / total) * 100, 1) if total else 0
        domain_scores = {
            dn: round(domain_correct.get(dn, 0) / domain_total[dn] * 100, 1)
            for dn in domain_total
        }

        session.test_score         = score
        session.test_domain_scores = json.dumps(domain_scores)

        # Domain from SINGLE SOURCE only
        chosen   = session.chosen_domain or state.get("domain", "your chosen domain")
        ratings  = json.loads(session.self_ratings or '{}')
        self_r   = ratings.get(chosen, state.get("confidence_rating", 3))
        self_pct = self_r * 20

        diff = score - self_pct
        if diff >= 10:
            gap_comment = f"🎉 You **exceeded your own expectations!** You scored {score}% but only rated yourself {self_pct}%. You know more than you think!"
        elif diff >= -10:
            gap_comment = f"✅ Your **self-assessment was accurate!** Your test score closely matches your confidence rating. Great self-awareness!"
        else:
            gap_comment = f"💡 There's a **gap between confidence and knowledge** — your test score ({score}%) was lower than your self-rating ({self_pct}%). This is completely normal and exactly what a roadmap fixes!"

        from models import Skill as SkillModel
        strong_skills = list({SkillModel.query.get(sid).name for sid in strong_ids if SkillModel.query.get(sid)})
        weak_skills   = list({SkillModel.query.get(sid).name for sid in weak_ids   if SkillModel.query.get(sid)})

        reply = REALITY_CHECK_INTRO.format(
            score=score, domain=chosen,
            self_rating=self_r, self_pct=self_pct,
            gap_comment=gap_comment
        )
        phase = PHASE_REALITY_CHECK
        extra = {
            "score": score, "domain_scores": domain_scores,
            "strong_skills": strong_skills, "weak_skills": weak_skills,
            "self_rating": self_r, "self_pct": self_pct,
            "gap_comment": gap_comment, "correct": correct, "total": total,
        }
        session.reality_summary = json.dumps(extra)
        state["test_score"]      = score
        state["assessment_done"] = True
        state["phase"]           = PHASE_REALITY_CHECK

    # ── PHASE: reality_check → roadmap ────────────────────────────────────────
    elif phase == PHASE_REALITY_CHECK:
        # Domain from SINGLE SOURCE only
        chosen  = session.chosen_domain or state.get("domain", "Software Engineering")
        reality = json.loads(session.reality_summary or '{}')
        weak    = reality.get('weak_skills', [])
        strong  = reality.get('strong_skills', [])

        from services.skill_gap import analyze_skill_gap
        user_skills = json.loads(session.extracted_skills or '[]')
        gap         = analyze_skill_gap(user_skills, chosen)
        missing     = gap.get('missing_skills', [])

        from services.roadmap_service import generate_roadmap
        rm = generate_roadmap(session.user_id, chosen, missing, weak)
        session.roadmap_id = rm.id

        # Resources for CORRECT domain
        from models import BuddyResource
        resources = BuddyResource.query.join(Domain).filter(
            Domain.name == chosen
        ).all()

        resource_map = {}
        for r in resources:
            skill_name = r.skill.name if r.skill else "General Resources"
            if skill_name not in resource_map:
                resource_map[skill_name] = []
            resource_map[skill_name].append({
                "title": r.title, "url": r.url, "platform": r.platform,
                "level": r.level, "is_free": r.is_free, "kind": r.kind
            })

        reply = (
            f"🗺️ Your **personalised {chosen} roadmap** is ready!\n\n"
            "Based on your test results, I've built a step-by-step plan targeting your exact gaps. "
            "Here's everything you need to go from where you are now to job-ready! 🚀"
        )
        phase = PHASE_ROADMAP
        extra = {
            "roadmap_id": rm.id, "domain": chosen,
            "resources": [
                {"title": r.title, "url": r.url, "kind": r.kind,
                 "platform": r.platform, "is_free": r.is_free, "level": r.level}
                for r in resources
            ],
            "resources_by_skill": resource_map
        }
        state["phase"] = PHASE_ROADMAP

    elif phase == PHASE_ROADMAP:
        reply = "You're all set! 🎉 Your roadmap is saved in your Progress tab. Come back anytime to track your journey. You've got this! 💪"
        phase = PHASE_DONE
        state["phase"] = PHASE_DONE

    # ── Finalise ───────────────────────────────────────────────────────────────
    history.append({"role": "buddy", "text": reply, "ts": datetime.utcnow().isoformat()})
    state["chat_history"] = history

    session.chat_history        = json.dumps(history)
    session.extracted_skills    = json.dumps(skills)
    session.extracted_interests = json.dumps(interests)
    session.phase               = phase
    session.updated_at          = datetime.utcnow()
    db.session.commit()

    _save_career_state(state)

    # DEBUG: Log what's being sent back
    print(f"[process_message] Returning response - Phase: {phase}, Extra: {extra}")
    if extra.get('redirect'):
        print(f"[process_message] ✓ Redirect included: {extra['redirect']}")
    
    return {"reply": reply, "phase": phase, "extra": extra, "extracted_skills": skills}


def start_session(user_id: int) -> tuple:
    BuddySession.query.filter_by(user_id=user_id).filter(
        BuddySession.phase != PHASE_DONE
    ).delete()

    session = BuddySession(user_id=user_id, phase=PHASE_CHAT)
    db.session.add(session)

    flask_session["career_state"] = {
        "skills": [], "domain": None, "confidence_rating": None,
        "test_score": None, "phase": "chat", "assessment_done": False,
        "chat_history": []
    }
    flask_session.modified = True

    greeting = "Hi! 👋 Tell me about your interests and skills — let's find your perfect career path!"
    history  = [{"role": "buddy", "text": greeting, "ts": datetime.utcnow().isoformat()}]
    session.chat_history = json.dumps(history)
    db.session.commit()

    return session, greeting
