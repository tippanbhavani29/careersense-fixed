# 🧠 CareerSense AI

AI-powered career guidance system — **fully Dockerized, runs in one command.**

---

## ⚡ Quick Start

### Prerequisites
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed and running

### Mac / Linux
```bash
chmod +x start.sh
./start.sh
```

### Windows
```
Double-click start.bat
```

### Manual
```bash
docker-compose up --build
```

Then open **http://localhost:5000**

> **First run takes ~60–90 seconds** — the container builds, seeds the database with 80+ skills and 50+ questions, and trains the Random Forest ML model.

---

## 🛑 Stop the App

```bash
# Mac/Linux
./stop.sh

# Windows
stop.bat

# Or manually
docker-compose down
```

Your data (DB + trained model) is preserved in a Docker volume between restarts.

---

## 📁 Project Structure

```
careersense/
├── Dockerfile              ← Multi-stage Docker build
├── docker-compose.yml      ← One-command orchestration
├── start.sh / start.bat    ← Convenience startup scripts
├── stop.sh  / stop.bat     ← Convenience stop scripts
│
├── app.py                  ← Flask app factory + Jinja2 filters
├── models.py               ← 10 SQLAlchemy models
├── seed_data.py            ← 80+ skills, 17 domains, 50+ questions
├── requirements.txt
│
├── ml_model/
│   ├── train.py            ← Random Forest (300 trees, CV-validated)
│   └── predictor.py        ← Domain probability predictor
│
├── services/
│   ├── recommender.py      ← Hybrid ML + data-driven engine
│   ├── assessment_service.py
│   ├── skill_gap.py
│   └── roadmap_service.py
│
├── routes/
│   ├── auth.py             ← Register / Login / Logout
│   └── main.py             ← All page routes + REST APIs
│
├── utils/
│   └── skill_normalizer.py ← Alias normalization
│
└── templates/              ← 11 HTML templates
    ├── base.html, index.html, dashboard.html
    ├── skills.html, assessment.html, result.html
    ├── skill_gap.html, roadmap.html, progress.html
    └── auth/login.html, auth/register.html
```

---

## 🌟 Features

| Feature | Details |
|---|---|
| **ML Recommendations** | Random Forest + data-driven blend → top 5 career domains with confidence % |
| **Skill Normalization** | "ml" → Machine Learning, "k8s" → Kubernetes, "js" → JavaScript |
| **Adaptive Assessment** | Easy/Medium/Hard questions, no repeats across sessions, real-time timer |
| **Skill Gap Analysis** | Readiness ring, required vs optional skills, prioritized action plan |
| **Personalized Roadmap** | 4-phase plan with projects, interactive progress sliders |
| **Progress Tracker** | Score trend charts, roadmap milestones, improvement % |
| **17 Career Domains** | Data Science, ML Eng, DevOps, Cybersecurity, Mobile, and more |

---

## 🔧 Configuration

Edit `docker-compose.yml` to change:

```yaml
environment:
  SECRET_KEY: "your-secret-key-here"
  DATABASE_URL: "sqlite:////data/careersense.db"
  # For PostgreSQL:
  # DATABASE_URL: "postgresql://user:pass@host/dbname"
```

---

## 🗄️ Data Persistence

The Docker volume `careersense_data` stores:
- `careersense.db` — SQLite database (all users, skills, assessments)
- `ml_model/` — Trained Random Forest model (so it doesn't retrain on restart)

To fully reset: `docker-compose down -v` (deletes the volume)

---

## 🛠 Tech Stack

- **Backend**: Flask 3.0, Flask-SQLAlchemy, Flask-Login
- **ML**: Scikit-learn (Random Forest), NumPy, Pandas, joblib
- **DB**: SQLite (default) / PostgreSQL (production-ready)
- **Frontend**: HTML5, CSS3, Vanilla JS, Chart.js 4.4
- **Container**: Python 3.11-slim, multi-stage build
