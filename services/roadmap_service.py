"""
services/roadmap_service.py — Generate personalized, phased learning roadmaps.
"""
import json
from datetime import datetime
from models import db, Roadmap, Domain, Progress

# Curated phase templates per domain type
PHASE_TEMPLATES = {
    "Data Science": [
        {"phase": 1, "title": "Python & Statistics Foundations", "weeks": "1-3",
         "topics": ["Python syntax & data structures", "NumPy & Pandas basics", "Descriptive statistics", "Probability fundamentals"],
         "projects": ["Exploratory Data Analysis on a public dataset (Kaggle)", "Build a statistical summary dashboard"]},
        {"phase": 2, "title": "Data Wrangling & Visualization", "weeks": "4-6",
         "topics": ["Data cleaning techniques", "Feature engineering", "Matplotlib & Seaborn", "Tableau / Power BI basics"],
         "projects": ["End-to-end data cleaning pipeline", "Interactive visualization notebook"]},
        {"phase": 3, "title": "Machine Learning Essentials", "weeks": "7-10",
         "topics": ["Supervised learning (regression, classification)", "Model evaluation & cross-validation", "Scikit-learn workflows", "Hyperparameter tuning"],
         "projects": ["Predictive model on real dataset", "Model comparison report"]},
        {"phase": 4, "title": "Advanced ML & Deployment", "weeks": "11-14",
         "topics": ["Ensemble methods (RF, XGBoost)", "Unsupervised learning", "Feature selection", "Basic model serving with Flask/FastAPI"],
         "projects": ["Capstone: End-to-end ML pipeline with deployment", "Kaggle competition entry"]},
    ],
    "Machine Learning Engineering": [
        {"phase": 1, "title": "ML Fundamentals & Python", "weeks": "1-3",
         "topics": ["ML algorithms deep-dive", "Scikit-learn & Pandas", "Model evaluation metrics", "Feature engineering"],
         "projects": ["Reproduce a paper's results from scratch"]},
        {"phase": 2, "title": "Production APIs & Containers", "weeks": "4-7",
         "topics": ["REST API design with FastAPI", "Docker fundamentals", "Model serialization (joblib/ONNX)", "API testing"],
         "projects": ["Serve an ML model via REST API in a Docker container"]},
        {"phase": 3, "title": "MLOps & CI/CD", "weeks": "8-11",
         "topics": ["ML pipelines (Airflow/Prefect)", "Model versioning (MLflow)", "CI/CD for ML", "Monitoring & alerting"],
         "projects": ["Build an automated retraining pipeline", "Set up model monitoring dashboard"]},
        {"phase": 4, "title": "Scaling & Cloud Deployment", "weeks": "12-16",
         "topics": ["Kubernetes for ML workloads", "AWS SageMaker / GCP Vertex", "A/B testing models", "Cost optimization"],
         "projects": ["Deploy a scalable ML service on cloud", "Implement shadow deployment"]},
    ],
    "AI / Deep Learning": [
        {"phase": 1, "title": "Deep Learning Foundations", "weeks": "1-4",
         "topics": ["Neural network fundamentals", "Backpropagation & optimizers", "PyTorch basics", "Loss functions"],
         "projects": ["Implement a neural network from scratch", "MNIST digit classifier"]},
        {"phase": 2, "title": "CNNs & Computer Vision", "weeks": "5-8",
         "topics": ["Convolutional neural networks", "Transfer learning", "Data augmentation", "Object detection basics"],
         "projects": ["Image classifier with transfer learning", "Fine-tune ResNet on custom dataset"]},
        {"phase": 3, "title": "Sequence Models & NLP", "weeks": "9-12",
         "topics": ["RNNs & LSTMs", "Attention mechanisms", "Transformers basics", "HuggingFace ecosystem"],
         "projects": ["Sentiment analysis model", "Text generation with GPT-2"]},
        {"phase": 4, "title": "Advanced Topics & Research", "weeks": "13-16",
         "topics": ["Generative models (VAE, GAN)", "RL fundamentals", "Model optimization (quantization, pruning)", "Reading & implementing papers"],
         "projects": ["Implement a GAN", "Paper reproduction project"]},
    ],
    "Backend Development": [
        {"phase": 1, "title": "Language & Fundamentals", "weeks": "1-3",
         "topics": ["Python/Node.js/Java deep dive", "OOP & design patterns", "Data structures & algorithms", "Git & version control"],
         "projects": ["CLI task manager", "Data structures library"]},
        {"phase": 2, "title": "Databases & APIs", "weeks": "4-7",
         "topics": ["SQL (PostgreSQL)", "NoSQL (MongoDB)", "REST API design", "Authentication & JWT"],
         "projects": ["Build a CRUD REST API", "Design and implement a normalized DB schema"]},
        {"phase": 3, "title": "System Design & Architecture", "weeks": "8-11",
         "topics": ["Microservices architecture", "Message queues (Redis/RabbitMQ)", "Caching strategies", "System design patterns"],
         "projects": ["Event-driven microservice", "URL shortener with caching"]},
        {"phase": 4, "title": "DevOps Integration", "weeks": "12-14",
         "topics": ["Docker & containers", "CI/CD pipelines", "Cloud basics (AWS/GCP)", "Performance profiling"],
         "projects": ["Deploy containerized API to cloud", "Load test and optimize an API"]},
    ],
    "Frontend Development": [
        {"phase": 1, "title": "HTML, CSS & JavaScript", "weeks": "1-3",
         "topics": ["Semantic HTML5", "CSS Flexbox & Grid", "JavaScript ES6+", "DOM manipulation"],
         "projects": ["Responsive portfolio website", "Interactive to-do list app"]},
        {"phase": 2, "title": "React & Modern Tooling", "weeks": "4-7",
         "topics": ["React components & hooks", "State management (Redux/Zustand)", "TypeScript basics", "Build tools (Vite, Webpack)"],
         "projects": ["React dashboard app", "E-commerce product listing page"]},
        {"phase": 3, "title": "Performance & Testing", "weeks": "8-10",
         "topics": ["Performance optimization (code splitting, lazy loading)", "Accessibility (WCAG)", "Unit testing (Jest)", "End-to-end testing (Playwright)"],
         "projects": ["Performance audit & optimize an existing app", "Comprehensive test suite for React app"]},
        {"phase": 4, "title": "Full Stack Integration", "weeks": "11-13",
         "topics": ["REST API integration", "Authentication flows", "Deployment (Vercel/Netlify)", "Next.js SSR basics"],
         "projects": ["Full-stack React + Node.js app", "Deploy to production with CI/CD"]},
    ],
    "DevOps Engineering": [
        {"phase": 1, "title": "Linux & Scripting", "weeks": "1-3",
         "topics": ["Linux administration", "Bash scripting", "Networking basics", "SSH & security"],
         "projects": ["Automate server setup with Bash", "Build a monitoring script"]},
        {"phase": 2, "title": "Containers & Orchestration", "weeks": "4-7",
         "topics": ["Docker in depth", "Kubernetes (Pods, Deployments, Services)", "Helm charts", "Container security"],
         "projects": ["Multi-container Docker Compose app", "Deploy app on local Kubernetes (minikube)"]},
        {"phase": 3, "title": "CI/CD & Infrastructure as Code", "weeks": "8-11",
         "topics": ["GitHub Actions / Jenkins", "Terraform", "Ansible", "GitOps with ArgoCD"],
         "projects": ["Full CI/CD pipeline for a web app", "IaC with Terraform on AWS"]},
        {"phase": 4, "title": "Monitoring & Cloud", "weeks": "12-15",
         "topics": ["Prometheus & Grafana", "Log aggregation (ELK)", "AWS/GCP core services", "SRE principles"],
         "projects": ["Production monitoring dashboard", "Cloud infrastructure project"]},
    ],
    "Cybersecurity": [
        {"phase": 1, "title": "Security Fundamentals", "weeks": "1-3",
         "topics": ["CIA triad & security principles", "Networking (TCP/IP, HTTP, DNS)", "Linux security", "Cryptography basics"],
         "projects": ["Set up a secure Linux server", "Implement basic encryption/decryption"]},
        {"phase": 2, "title": "Web Security & OWASP", "weeks": "4-7",
         "topics": ["OWASP Top 10", "SQL injection & XSS hands-on", "Burp Suite basics", "Authentication vulnerabilities"],
         "projects": ["OWASP WebGoat exercises", "Secure a vulnerable web app"]},
        {"phase": 3, "title": "Penetration Testing", "weeks": "8-11",
         "topics": ["Reconnaissance techniques", "Exploitation with Metasploit", "Privilege escalation", "CTF challenges"],
         "projects": ["Complete 5 HackTheBox machines", "Write a pen test report"]},
        {"phase": 4, "title": "Incident Response & Compliance", "weeks": "12-15",
         "topics": ["SIEM tools", "Incident response playbooks", "GDPR/SOC2 basics", "Threat intelligence"],
         "projects": ["Build a SIEM lab", "Draft an incident response plan"]},
    ],
    "Mobile App Development": [
        {"phase": 1, "title": "Mobile Fundamentals", "weeks": "1-3",
         "topics": ["Dart/JavaScript/Kotlin basics", "Mobile UI design principles", "React Native or Flutter setup", "Navigation patterns"],
         "projects": ["Simple mobile UI clone (e.g., Spotify)", "Cross-platform to-do app"]},
        {"phase": 2, "title": "Data & APIs", "weeks": "4-7",
         "topics": ["REST API integration", "Local storage & SQLite", "State management", "Authentication flows"],
         "projects": ["Weather app with live API", "Note-taking app with local persistence"]},
        {"phase": 3, "title": "Native Features & Performance", "weeks": "8-11",
         "topics": ["Camera, GPS, push notifications", "App performance optimization", "Background services", "Error tracking"],
         "projects": ["Location-based app", "Implement push notifications"]},
        {"phase": 4, "title": "Deployment & Store Publishing", "weeks": "12-14",
         "topics": ["App Store & Play Store guidelines", "Code signing & certificates", "Analytics & crash reporting", "CI/CD for mobile"],
         "projects": ["Publish an app to the Play Store", "Set up mobile CI/CD with Fastlane"]},
    ],
}

# Default template for domains without a specific one
DEFAULT_TEMPLATE = [
    {"phase": 1, "title": "Foundations", "weeks": "1-4",
     "topics": ["Core language/platform fundamentals", "Basic tools & environment setup", "Version control (Git)", "Problem-solving practice"],
     "projects": ["Environment setup & first working project", "LeetCode/HackerRank practice (Easy)"]},
    {"phase": 2, "title": "Core Skills", "weeks": "5-9",
     "topics": ["Key frameworks & libraries", "Domain-specific patterns", "Database & data handling", "Testing basics"],
     "projects": ["Build a functional mini-application", "Add a test suite to your project"]},
    {"phase": 3, "title": "Real-World Application", "weeks": "10-13",
     "topics": ["Advanced patterns & best practices", "Performance & scalability", "Security basics", "Code reviews & collaboration"],
     "projects": ["End-to-end project with real-world scope", "Open source contribution"]},
    {"phase": 4, "title": "Portfolio & Job Readiness", "weeks": "14-16",
     "topics": ["System design basics", "Portfolio projects", "Interview preparation", "Domain certifications"],
     "projects": ["Capstone project for portfolio", "Mock interview practice"]},
]


def generate_roadmap(user_id: int, domain_name: str,
                     missing_skills: list, weak_skills: list) -> Roadmap:
    """
    Generate a personalized roadmap.
    Injects missing/weak skills into the relevant phases.
    """
    domain = Domain.query.filter_by(name=domain_name).first()
    if not domain:
        raise ValueError(f"Domain '{domain_name}' not found")

    template = PHASE_TEMPLATES.get(domain_name, DEFAULT_TEMPLATE)
    phases = []

    for i, phase_template in enumerate(template):
        phase = dict(phase_template)
        phase["completed"] = False
        phase["completion_pct"] = 0

        # Inject missing skills into phase 1 or 2 topics
        if i == 0 and missing_skills:
            phase["topics"] = [f"🎯 Priority: {s}" for s in missing_skills[:2]] + phase["topics"]
        if i == 1 and weak_skills:
            phase["topics"] = phase["topics"] + [f"🔧 Strengthen: {s}" for s in weak_skills[:2]]

        phases.append(phase)

    # Remove existing roadmap for this domain
    existing = Roadmap.query.filter_by(user_id=user_id, domain_id=domain.id).first()
    if existing:
        db.session.delete(existing)
        db.session.flush()

    roadmap = Roadmap(
        user_id=user_id,
        domain_id=domain.id,
        phases=json.dumps(phases),
        updated_at=datetime.utcnow()
    )
    db.session.add(roadmap)

    # Log progress event
    progress = Progress(
        user_id=user_id,
        roadmap_id=None,
        event_type='roadmap_created',
        score=0,
        details=json.dumps({"domain": domain_name})
    )
    db.session.add(progress)
    db.session.commit()
    return roadmap


def update_phase_completion(roadmap_id: int, phase_index: int,
                             completion_pct: int, user_id: int) -> Roadmap:
    roadmap = Roadmap.query.get(roadmap_id)
    if not roadmap or roadmap.user_id != user_id:
        raise PermissionError("Roadmap not found or access denied")

    phases = json.loads(roadmap.phases)
    if 0 <= phase_index < len(phases):
        phases[phase_index]["completion_pct"] = completion_pct
        phases[phase_index]["completed"] = completion_pct >= 100

    roadmap.phases = json.dumps(phases)
    roadmap.updated_at = datetime.utcnow()

    # Compute overall roadmap completion
    overall = sum(p["completion_pct"] for p in phases) / len(phases) if phases else 0

    progress = Progress(
        user_id=user_id,
        roadmap_id=roadmap_id,
        event_type='roadmap_phase',
        score=overall,
        details=json.dumps({"phase": phase_index, "completion_pct": completion_pct})
    )
    db.session.add(progress)
    db.session.commit()
    return roadmap
