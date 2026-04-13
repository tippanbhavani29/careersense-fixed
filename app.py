"""app.py — CareerSense AI + CareerBuddy AI"""
import os, json
from flask import Flask, app
from flask_login import LoginManager
from models import db, User

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.environ.get('DATA_DIR', BASE_DIR)
ML_DIR   = os.path.join(BASE_DIR, 'ml_model')


def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'careersense-dev-secret-2024')
    default_db = f"sqlite:///{os.path.join(DATA_DIR, 'careersense.db')}"
    app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', default_db)
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    db.init_app(app)

    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to continue.'
    login_manager.login_message_category = 'error'
    
    @app.context_processor
    def inject_latest_result():
        from models import Result
        from flask_login import current_user

        if current_user.is_authenticated:
            latest = Result.query.filter_by(user_id=current_user.id)\
                .order_by(Result.created_at.desc()).first()
            return dict(latest_result=latest)

        return dict(latest_result=None)
    @login_manager.user_loader
    def load_user(uid):
        return User.query.get(int(uid))

    @app.template_filter('from_json')
    def from_json_filter(s):
        if not s: return []
        try: return json.loads(s)
        except: return []

    @app.template_filter('tojson_safe')
    def tojson_safe(s): return json.dumps(s)

    # Blueprints
    from routes.auth  import auth_bp
    from routes.main  import main_bp
    from routes.buddy import buddy_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(buddy_bp)

    with app.app_context():
        db.create_all()
        from seed_data import seed
        seed(app)

        from services.chatbot.buddy_resources import seed_resources
        seed_resources(app)

        model_path = os.path.join(ML_DIR, 'rf_model.joblib')
        if not os.path.exists(model_path):
            print("Training ML model (first run)...")
            try:
                from ml_model.train import train
                train()
            except Exception as e:
                print(f"ML training failed: {e}")

    from routes.skills import skills_bp
    app.register_blueprint(skills_bp)
    """
services/chatbot/buddy_resources.py
Seed curated learning resources for every domain.
"""
    return app
RESOURCES = [
    # ── Data Science ──────────────────────────────────────────────────────────
    {"domain": "Data Science", "skill": "Python", "title": "Python for Everybody (Coursera)", "url": "https://www.coursera.org/specializations/python", "kind": "course", "is_free": True, "level": "beginner", "platform": "Coursera"},
    {"domain": "Data Science", "skill": "Statistics", "title": "Statistics with Python (Coursera)", "url": "https://www.coursera.org/specializations/statistics-with-python", "kind": "course", "is_free": True, "level": "beginner", "platform": "Coursera"},
    {"domain": "Data Science", "skill": "Pandas", "title": "Kaggle Pandas Course", "url": "https://www.kaggle.com/learn/pandas", "kind": "course", "is_free": True, "level": "beginner", "platform": "Kaggle"},
    {"domain": "Data Science", "skill": "Machine Learning", "title": "ML Crash Course — Google", "url": "https://developers.google.com/machine-learning/crash-course", "kind": "course", "is_free": True, "level": "beginner", "platform": "Google"},
    {"domain": "Data Science", "skill": "Data Visualization", "title": "Data Visualization with Python — IBM", "url": "https://www.coursera.org/learn/python-for-data-visualization", "kind": "course", "is_free": True, "level": "intermediate", "platform": "Coursera"},
    {"domain": "Data Science", "skill": None, "title": "Hands-On ML with Scikit-Learn, Keras & TF (Book)", "url": "https://www.oreilly.com/library/view/hands-on-machine-learning/9781492032632/", "kind": "book", "is_free": False, "level": "intermediate", "platform": "O'Reilly"},
    {"domain": "Data Science", "skill": None, "title": "Kaggle Competitions (Practice)", "url": "https://www.kaggle.com/competitions", "kind": "project", "is_free": True, "level": "intermediate", "platform": "Kaggle"},

    # ── Machine Learning Engineering ─────────────────────────────────────────
    {"domain": "Machine Learning Engineering", "skill": "Machine Learning", "title": "ML Specialization — Andrew Ng", "url": "https://www.coursera.org/specializations/machine-learning-introduction", "kind": "course", "is_free": True, "level": "beginner", "platform": "Coursera"},
    {"domain": "Machine Learning Engineering", "skill": "MLOps", "title": "MLOps Specialization — DeepLearning.AI", "url": "https://www.coursera.org/specializations/machine-learning-engineering-for-production-mlops", "kind": "course", "is_free": True, "level": "advanced", "platform": "Coursera"},
    {"domain": "Machine Learning Engineering", "skill": "Docker", "title": "Docker for Beginners — TechWorld", "url": "https://www.youtube.com/watch?v=3c-iBn73dDE", "kind": "video", "is_free": True, "level": "beginner", "platform": "YouTube"},
    {"domain": "Machine Learning Engineering", "skill": "REST APIs", "title": "FastAPI Full Course", "url": "https://www.youtube.com/watch?v=0sOvCWFmrtA", "kind": "video", "is_free": True, "level": "intermediate", "platform": "YouTube"},
    {"domain": "Machine Learning Engineering", "skill": None, "title": "Made With ML — MLOps Guide", "url": "https://madewithml.com", "kind": "article", "is_free": True, "level": "intermediate", "platform": "Made With ML"},

    # ── AI / Deep Learning ────────────────────────────────────────────────────
    {"domain": "AI / Deep Learning", "skill": "Deep Learning", "title": "Deep Learning Specialization — Andrew Ng", "url": "https://www.coursera.org/specializations/deep-learning", "kind": "course", "is_free": True, "level": "intermediate", "platform": "Coursera"},
    {"domain": "AI / Deep Learning", "skill": "PyTorch", "title": "PyTorch Official Tutorials", "url": "https://pytorch.org/tutorials/", "kind": "course", "is_free": True, "level": "intermediate", "platform": "PyTorch"},
    {"domain": "AI / Deep Learning", "skill": "TensorFlow", "title": "TensorFlow Developer Certificate", "url": "https://www.coursera.org/professional-certificates/tensorflow-in-practice", "kind": "course", "is_free": True, "level": "intermediate", "platform": "Coursera"},
    {"domain": "AI / Deep Learning", "skill": None, "title": "fast.ai Practical Deep Learning", "url": "https://course.fast.ai", "kind": "course", "is_free": True, "level": "intermediate", "platform": "fast.ai"},
    {"domain": "AI / Deep Learning", "skill": None, "title": "Papers with Code — Latest Research", "url": "https://paperswithcode.com", "kind": "article", "is_free": True, "level": "advanced", "platform": "Papers With Code"},

    # ── NLP Engineering ───────────────────────────────────────────────────────
    {"domain": "NLP Engineering", "skill": "NLP", "title": "NLP Specialization — DeepLearning.AI", "url": "https://www.coursera.org/specializations/natural-language-processing", "kind": "course", "is_free": True, "level": "intermediate", "platform": "Coursera"},
    {"domain": "NLP Engineering", "skill": "Transformers", "title": "HuggingFace NLP Course (Free)", "url": "https://huggingface.co/learn/nlp-course", "kind": "course", "is_free": True, "level": "intermediate", "platform": "HuggingFace"},
    {"domain": "NLP Engineering", "skill": None, "title": "spaCy Official Course", "url": "https://course.spacy.io", "kind": "course", "is_free": True, "level": "beginner", "platform": "spaCy"},

    # ── Computer Vision ───────────────────────────────────────────────────────
    {"domain": "Computer Vision", "skill": "Computer Vision", "title": "CS231n: Convolutional Neural Networks — Stanford", "url": "http://cs231n.stanford.edu/", "kind": "course", "is_free": True, "level": "advanced", "platform": "Stanford"},
    {"domain": "Computer Vision", "skill": "Computer Vision", "title": "OpenCV Python Course — freeCodeCamp", "url": "https://www.youtube.com/watch?v=oXlwWbU8l2o", "kind": "video", "is_free": True, "level": "beginner", "platform": "YouTube"},
    {"domain": "Computer Vision", "skill": None, "title": "Roboflow: Computer Vision Projects", "url": "https://roboflow.com", "kind": "project", "is_free": True, "level": "intermediate", "platform": "Roboflow"},

    # ── Data Analytics ────────────────────────────────────────────────────────
    {"domain": "Data Analytics", "skill": "SQL", "title": "SQL for Data Analysis — Mode", "url": "https://mode.com/sql-tutorial/", "kind": "course", "is_free": True, "level": "beginner", "platform": "Mode"},
    {"domain": "Data Analytics", "skill": "Data Visualization", "title": "Google Data Analytics Certificate", "url": "https://www.coursera.org/professional-certificates/google-data-analytics", "kind": "course", "is_free": True, "level": "beginner", "platform": "Coursera"},
    {"domain": "Data Analytics", "skill": None, "title": "Tableau Public — Free Practice", "url": "https://public.tableau.com", "kind": "project", "is_free": True, "level": "beginner", "platform": "Tableau"},

    # ── Analytics Engineering ─────────────────────────────────────────────────
    {"domain": "Analytics Engineering", "skill": "dbt", "title": "dbt Learn — Official Free Course", "url": "https://courses.getdbt.com", "kind": "course", "is_free": True, "level": "beginner", "platform": "dbt"},
    {"domain": "Analytics Engineering", "skill": "ETL", "title": "Data Engineering Zoomcamp (Free)", "url": "https://github.com/DataTalksClub/data-engineering-zoomcamp", "kind": "course", "is_free": True, "level": "intermediate", "platform": "GitHub"},

    # ── Backend Development ───────────────────────────────────────────────────
    {"domain": "Backend Development", "skill": "REST APIs", "title": "The Odin Project — Backend", "url": "https://www.theodinproject.com/paths/full-stack-javascript", "kind": "course", "is_free": True, "level": "beginner", "platform": "Odin Project"},
    {"domain": "Backend Development", "skill": "Django", "title": "Django for Beginners (Book + Tutorial)", "url": "https://djangoforbeginners.com", "kind": "book", "is_free": False, "level": "beginner", "platform": "Django"},
    {"domain": "Backend Development", "skill": "System Design", "title": "System Design Primer — GitHub", "url": "https://github.com/donnemartin/system-design-primer", "kind": "article", "is_free": True, "level": "intermediate", "platform": "GitHub"},
    {"domain": "Backend Development", "skill": "SQL", "title": "SQLZoo — Interactive SQL", "url": "https://sqlzoo.net", "kind": "course", "is_free": True, "level": "beginner", "platform": "SQLZoo"},

    # ── Frontend Development ──────────────────────────────────────────────────
    {"domain": "Frontend Development", "skill": "HTML/CSS", "title": "The Odin Project — Foundations", "url": "https://www.theodinproject.com/paths/foundations", "kind": "course", "is_free": True, "level": "beginner", "platform": "Odin Project"},
    {"domain": "Frontend Development", "skill": "JavaScript", "title": "javascript.info — Modern JS Tutorial", "url": "https://javascript.info", "kind": "course", "is_free": True, "level": "beginner", "platform": "javascript.info"},
    {"domain": "Frontend Development", "skill": "React", "title": "React Official Docs + Tutorial", "url": "https://react.dev/learn", "kind": "course", "is_free": True, "level": "intermediate", "platform": "React"},
    {"domain": "Frontend Development", "skill": None, "title": "Frontend Mentor — Real Projects", "url": "https://www.frontendmentor.io", "kind": "project", "is_free": True, "level": "beginner", "platform": "Frontend Mentor"},

    # ── Full Stack Development ────────────────────────────────────────────────
    {"domain": "Full Stack Development", "skill": "Node.js", "title": "Full Stack Open — University of Helsinki", "url": "https://fullstackopen.com", "kind": "course", "is_free": True, "level": "intermediate", "platform": "Helsinki Uni"},
    {"domain": "Full Stack Development", "skill": None, "title": "freeCodeCamp Full Stack Curriculum", "url": "https://www.freecodecamp.org/learn", "kind": "course", "is_free": True, "level": "beginner", "platform": "freeCodeCamp"},

    # ── DevOps Engineering ────────────────────────────────────────────────────
    {"domain": "DevOps Engineering", "skill": "Docker", "title": "Docker & Kubernetes — Udemy (TechWorld)", "url": "https://www.udemy.com/course/docker-kubernetes-the-practical-guide/", "kind": "course", "is_free": False, "level": "beginner", "platform": "Udemy"},
    {"domain": "DevOps Engineering", "skill": "Kubernetes", "title": "Kubernetes Basics — Official Docs", "url": "https://kubernetes.io/docs/tutorials/kubernetes-basics/", "kind": "course", "is_free": True, "level": "beginner", "platform": "Kubernetes"},
    {"domain": "DevOps Engineering", "skill": "CI/CD", "title": "GitHub Actions Docs + Examples", "url": "https://docs.github.com/en/actions", "kind": "article", "is_free": True, "level": "beginner", "platform": "GitHub"},
    {"domain": "DevOps Engineering", "skill": "Terraform", "title": "Terraform Getting Started — HashiCorp", "url": "https://developer.hashicorp.com/terraform/tutorials", "kind": "course", "is_free": True, "level": "beginner", "platform": "HashiCorp"},

    # ── Cloud Engineering ─────────────────────────────────────────────────────
    {"domain": "Cloud Engineering", "skill": "AWS", "title": "AWS Cloud Practitioner Essentials (Free)", "url": "https://aws.amazon.com/training/digital/aws-cloud-practitioner-essentials/", "kind": "course", "is_free": True, "level": "beginner", "platform": "AWS"},
    {"domain": "Cloud Engineering", "skill": "GCP", "title": "Google Cloud Skills Boost (Free tier)", "url": "https://cloudskillsboost.google", "kind": "course", "is_free": True, "level": "beginner", "platform": "Google Cloud"},
    {"domain": "Cloud Engineering", "skill": "Azure", "title": "Microsoft Learn — Azure Fundamentals", "url": "https://learn.microsoft.com/en-us/training/paths/azure-fundamentals/", "kind": "course", "is_free": True, "level": "beginner", "platform": "Microsoft Learn"},

    # ── Cybersecurity ─────────────────────────────────────────────────────────
    {"domain": "Cybersecurity", "skill": "Cybersecurity", "title": "TryHackMe — Learn by Hacking", "url": "https://tryhackme.com", "kind": "project", "is_free": True, "level": "beginner", "platform": "TryHackMe"},
    {"domain": "Cybersecurity", "skill": "Penetration Testing", "title": "HackTheBox — CTF Labs", "url": "https://www.hackthebox.com", "kind": "project", "is_free": True, "level": "intermediate", "platform": "HackTheBox"},
    {"domain": "Cybersecurity", "skill": "OWASP", "title": "OWASP WebGoat — Practice App", "url": "https://owasp.org/www-project-webgoat/", "kind": "project", "is_free": True, "level": "beginner", "platform": "OWASP"},
    {"domain": "Cybersecurity", "skill": None, "title": "Google Cybersecurity Certificate", "url": "https://www.coursera.org/professional-certificates/google-cybersecurity", "kind": "course", "is_free": True, "level": "beginner", "platform": "Coursera"},

    # ── Mobile App Development ────────────────────────────────────────────────
    {"domain": "Mobile App Development", "skill": "Flutter", "title": "Flutter Official Docs + Codelabs", "url": "https://flutter.dev/learn", "kind": "course", "is_free": True, "level": "beginner", "platform": "Flutter"},
    {"domain": "Mobile App Development", "skill": "React Native", "title": "React Native Tutorial — Official", "url": "https://reactnative.dev/docs/tutorial", "kind": "course", "is_free": True, "level": "beginner", "platform": "React Native"},
    {"domain": "Mobile App Development", "skill": "Android Development", "title": "Android Basics with Compose — Google", "url": "https://developer.android.com/courses/android-basics-compose/course", "kind": "course", "is_free": True, "level": "beginner", "platform": "Google"},

    # ── Software Engineering ──────────────────────────────────────────────────
    {"domain": "Software Engineering", "skill": "Data Structures", "title": "NeetCode — DSA Roadmap", "url": "https://neetcode.io/roadmap", "kind": "course", "is_free": True, "level": "beginner", "platform": "NeetCode"},
    {"domain": "Software Engineering", "skill": "System Design", "title": "Grokking System Design Interview", "url": "https://www.designgurus.io/course/grokking-the-system-design-interview", "kind": "course", "is_free": False, "level": "intermediate", "platform": "Design Gurus"},
    {"domain": "Software Engineering", "skill": "Design Patterns", "title": "Refactoring.Guru — Design Patterns", "url": "https://refactoring.guru/design-patterns", "kind": "article", "is_free": True, "level": "intermediate", "platform": "Refactoring.Guru"},
    {"domain": "Software Engineering", "skill": None, "title": "LeetCode — Coding Practice", "url": "https://leetcode.com", "kind": "project", "is_free": True, "level": "beginner", "platform": "LeetCode"},

    # ── QA / Testing ──────────────────────────────────────────────────────────
    {"domain": "QA / Testing", "skill": "Testing", "title": "ISTQB Foundation — Free Study Guide", "url": "https://www.istqb.org/certifications/certified-tester-foundation-level", "kind": "course", "is_free": True, "level": "beginner", "platform": "ISTQB"},
    {"domain": "QA / Testing", "skill": "Testing", "title": "Selenium Python Tutorial", "url": "https://selenium-python.readthedocs.io", "kind": "course", "is_free": True, "level": "beginner", "platform": "Selenium"},

    # ── Product Engineering ───────────────────────────────────────────────────
    {"domain": "Product Engineering", "skill": "Agile", "title": "Product Management Fundamentals — Coursera", "url": "https://www.coursera.org/learn/uva-darden-digital-product-management", "kind": "course", "is_free": True, "level": "beginner", "platform": "Coursera"},
    {"domain": "Product Engineering", "skill": None, "title": "Inspired: How Tech Companies Build Products (Book)", "url": "https://www.amazon.com/INSPIRED-Create-Tech-Products-Customers/dp/1119387507", "kind": "book", "is_free": False, "level": "intermediate", "platform": "Amazon"},
]


def seed_resources(app):
    from models import db, BuddyResource, Domain, Skill
    with app.app_context():
        if BuddyResource.query.count() > 0:
            return
        for r in RESOURCES:
            dom = Domain.query.filter_by(name=r["domain"]).first()
            if not dom:
                continue
            sk = Skill.query.filter_by(name=r.get("skill")).first() if r.get("skill") else None
            db.session.add(BuddyResource(
                domain_id=dom.id,
                skill_id=sk.id if sk else None,
                title=r["title"],
                url=r["url"],
                kind=r["kind"],
                is_free=r["is_free"],
                level=r["level"],
                platform=r["platform"]
            ))
        db.session.commit()
        print(f"✅ Seeded {len(RESOURCES)} learning resources.")
 

if __name__ == '__main__':
    app = create_app()
    port  = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_ENV', 'production') != 'production'
    print(f"\n  CareerSense AI running at http://localhost:{port}\n")
    app.run(debug=debug, port=port, host='0.0.0.0')
