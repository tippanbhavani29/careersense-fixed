from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime
import json

db = SQLAlchemy()

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(256))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user_skills = db.relationship('UserSkill', backref='user', lazy=True)
    assessments = db.relationship('Assessment', backref='user', lazy=True)
    roadmaps = db.relationship('Roadmap', backref='user', lazy=True)
    progress_logs = db.relationship('Progress', backref='user', lazy=True)


class Skill(db.Model):
    __tablename__ = 'skills'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    category = db.Column(db.String(50))  # programming, ml, cloud, etc.
    aliases = db.Column(db.Text, default='[]')  # JSON list of aliases

    def get_aliases(self):
        return json.loads(self.aliases or '[]')


class UserSkill(db.Model):
    __tablename__ = 'user_skills'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    skill_id = db.Column(db.Integer, db.ForeignKey('skills.id'), nullable=False)
    proficiency = db.Column(db.Float, default=0.5)  # 0.0 - 1.0
    added_at = db.Column(db.DateTime, default=datetime.utcnow)

    skill = db.relationship('Skill')


class Domain(db.Model):
    __tablename__ = 'domains'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.Text)
    icon = db.Column(db.String(50), default='briefcase')

    skill_maps = db.relationship('SkillDomainMap', backref='domain', lazy=True)
    questions = db.relationship('Question', backref='domain', lazy=True)


class SkillDomainMap(db.Model):
    __tablename__ = 'skill_domain_map'
    id = db.Column(db.Integer, primary_key=True)
    skill_id = db.Column(db.Integer, db.ForeignKey('skills.id'), nullable=False)
    domain_id = db.Column(db.Integer, db.ForeignKey('domains.id'), nullable=False)
    weight = db.Column(db.Float, default=1.0)  # importance weight 0.1–1.0
    is_required = db.Column(db.Boolean, default=False)

    skill = db.relationship('Skill')


class Question(db.Model):
    __tablename__ = 'questions'
    id = db.Column(db.Integer, primary_key=True)
    domain_id = db.Column(db.Integer, db.ForeignKey('domains.id'), nullable=False)
    skill_id = db.Column(db.Integer, db.ForeignKey('skills.id'), nullable=True)
    text = db.Column(db.Text, nullable=False)
    option_a = db.Column(db.String(300))
    option_b = db.Column(db.String(300))
    option_c = db.Column(db.String(300))
    option_d = db.Column(db.String(300))
    correct_option = db.Column(db.String(1))  # 'a','b','c','d'
    difficulty = db.Column(db.String(10), default='medium')  # easy/medium/hard
    explanation = db.Column(db.Text)

    skill = db.relationship('Skill')


class Assessment(db.Model):
    __tablename__ = 'assessments'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    domains_tested = db.Column(db.Text)  # JSON list
    questions_data = db.Column(db.Text)  # JSON list of question ids
    answers_data = db.Column(db.Text)    # JSON dict {q_id: answer}
    score = db.Column(db.Float, default=0.0)
    domain_scores = db.Column(db.Text, default='{}')  # JSON
    confidence_rating = db.Column(db.Integer, default=0)  # 1-5 self-assessment
    started_at = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime)
    status = db.Column(db.String(20), default='pending')  # pending/completed

    results = db.relationship('Result', backref='assessment', lazy=True)


class Result(db.Model):
    __tablename__ = 'results'
    id = db.Column(db.Integer, primary_key=True)
    assessment_id = db.Column(db.Integer, db.ForeignKey('assessments.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    overall_score = db.Column(db.Float)
    domain_scores = db.Column(db.Text, default='{}')
    strong_skills = db.Column(db.Text, default='[]')
    weak_skills = db.Column(db.Text, default='[]')
    missing_skills = db.Column(db.Text, default='[]')
    top_domains = db.Column(db.Text, default='[]')
    recommendations = db.Column(db.Text, default='[]')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Roadmap(db.Model):
    __tablename__ = 'roadmap'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    domain_id = db.Column(db.Integer, db.ForeignKey('domains.id'), nullable=False)
    phases = db.Column(db.Text, default='[]')  # JSON list of phase objects
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow)

    domain = db.relationship('Domain')


class Progress(db.Model):
    __tablename__ = 'progress'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    roadmap_id = db.Column(db.Integer, db.ForeignKey('roadmap.id'), nullable=True)
    assessment_id = db.Column(db.Integer, db.ForeignKey('assessments.id'), nullable=True)
    event_type = db.Column(db.String(50))  # 'assessment', 'roadmap_phase', 'skill_added'
    score = db.Column(db.Float)
    details = db.Column(db.Text, default='{}')  # JSON
    logged_at = db.Column(db.DateTime, default=datetime.utcnow)


# ═══════════════════════════════════════════════════════
# CAREERBUDDY AI — Additional Models
# ═══════════════════════════════════════════════════════

class BuddySession(db.Model):
    """One full CareerBuddy conversation → domains → test → result"""
    __tablename__ = 'buddy_sessions'
    id            = db.Column(db.Integer, primary_key=True)
    user_id       = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    phase         = db.Column(db.String(30), default='chat')
    # chat: extracting skills/interests
    # domain_select: showing 5 domains, user picks + self-rates
    # test: MCQ test
    # reality_check: post-test analysis
    # roadmap: personalised roadmap
    # done: completed

    # Extracted data (JSON strings)
    extracted_skills    = db.Column(db.Text, default='[]')
    extracted_interests = db.Column(db.Text, default='[]')
    chat_history        = db.Column(db.Text, default='[]')
    # [{role:'buddy'|'user', text:'...', ts:'...'}]

    # Domain selection
    suggested_domains   = db.Column(db.Text, default='[]')   # top-5 domain names
    chosen_domain       = db.Column(db.String(100))
    self_ratings        = db.Column(db.Text, default='{}')   # {domain: 1-5}

    # Test
    test_question_ids   = db.Column(db.Text, default='[]')
    test_answers        = db.Column(db.Text, default='{}')
    test_score          = db.Column(db.Float)
    test_domain_scores  = db.Column(db.Text, default='{}')

    # Reality check + roadmap
    reality_summary     = db.Column(db.Text)
    roadmap_id          = db.Column(db.Integer, db.ForeignKey('roadmap.id'), nullable=True)

    created_at  = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at  = db.Column(db.DateTime, default=datetime.utcnow)

    user    = db.relationship('User', backref='buddy_sessions')
    roadmap = db.relationship('Roadmap', foreign_keys=[roadmap_id])


class BuddyResource(db.Model):
    """Learning resources per domain + skill"""
    __tablename__ = 'buddy_resources'
    id         = db.Column(db.Integer, primary_key=True)
    domain_id  = db.Column(db.Integer, db.ForeignKey('domains.id'), nullable=False)
    skill_id   = db.Column(db.Integer, db.ForeignKey('skills.id'), nullable=True)
    title      = db.Column(db.String(200), nullable=False)
    url        = db.Column(db.String(500))
    kind       = db.Column(db.String(30))   # course / book / video / article / project
    is_free    = db.Column(db.Boolean, default=True)
    level      = db.Column(db.String(20))   # beginner / intermediate / advanced
    platform   = db.Column(db.String(60))

    domain = db.relationship('Domain')
    skill  = db.relationship('Skill')
