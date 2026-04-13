"""
seed_data.py - Seeds the database with skills, domains, mappings, and questions.
Run once after creating the DB.
"""
import json
from models import db, Skill, Domain, SkillDomainMap, Question

# ─────────────────────────────────────────────
# SKILLS (80+ with categories and aliases)
# ─────────────────────────────────────────────
SKILLS = [
    # Programming Languages
    {"name": "Python", "category": "programming", "aliases": ["py", "python3"]},
    {"name": "JavaScript", "category": "programming", "aliases": ["js", "es6", "ecmascript"]},
    {"name": "TypeScript", "category": "programming", "aliases": ["ts"]},
    {"name": "Java", "category": "programming", "aliases": ["java8", "java11"]},
    {"name": "C++", "category": "programming", "aliases": ["cpp", "c plus plus"]},
    {"name": "C", "category": "programming", "aliases": []},
    {"name": "Go", "category": "programming", "aliases": ["golang"]},
    {"name": "Rust", "category": "programming", "aliases": []},
    {"name": "Kotlin", "category": "programming", "aliases": []},
    {"name": "Swift", "category": "programming", "aliases": []},
    {"name": "R", "category": "programming", "aliases": ["r-lang", "rstats"]},
    {"name": "Scala", "category": "programming", "aliases": []},
    {"name": "PHP", "category": "programming", "aliases": []},
    {"name": "Ruby", "category": "programming", "aliases": []},
    {"name": "Dart", "category": "programming", "aliases": []},

    # ML / AI
    {"name": "Machine Learning", "category": "ml", "aliases": ["ml", "supervised learning", "unsupervised learning"]},
    {"name": "Deep Learning", "category": "ml", "aliases": ["dl", "neural networks", "ann"]},
    {"name": "TensorFlow", "category": "ml", "aliases": ["tf", "tensorflow2"]},
    {"name": "PyTorch", "category": "ml", "aliases": ["torch"]},
    {"name": "Keras", "category": "ml", "aliases": []},
    {"name": "Scikit-learn", "category": "ml", "aliases": ["sklearn", "scikit learn"]},
    {"name": "XGBoost", "category": "ml", "aliases": ["xgb", "gradient boosting"]},
    {"name": "LightGBM", "category": "ml", "aliases": ["lgbm"]},
    {"name": "NLP", "category": "ml", "aliases": ["natural language processing", "text processing", "nlp"]},
    {"name": "Computer Vision", "category": "ml", "aliases": ["cv", "image processing", "opencv"]},
    {"name": "Reinforcement Learning", "category": "ml", "aliases": ["rl"]},
    {"name": "Transformers", "category": "ml", "aliases": ["huggingface", "bert", "gpt", "llm"]},
    {"name": "Feature Engineering", "category": "ml", "aliases": ["feature extraction"]},
    {"name": "Model Evaluation", "category": "ml", "aliases": ["model metrics", "evaluation metrics"]},
    {"name": "MLOps", "category": "ml", "aliases": ["ml ops", "ml pipelines", "model deployment"]},

    # Data
    {"name": "SQL", "category": "data", "aliases": ["mysql", "postgresql", "sqlite", "database queries"]},
    {"name": "NoSQL", "category": "data", "aliases": ["mongodb", "cassandra", "dynamodb"]},
    {"name": "Pandas", "category": "data", "aliases": ["dataframes"]},
    {"name": "NumPy", "category": "data", "aliases": ["numpy arrays"]},
    {"name": "Data Visualization", "category": "data", "aliases": ["visualization", "matplotlib", "seaborn", "plotly", "tableau", "power bi"]},
    {"name": "Statistics", "category": "data", "aliases": ["statistical analysis", "probability", "hypothesis testing"]},
    {"name": "ETL", "category": "data", "aliases": ["data pipeline", "data ingestion", "airflow", "spark"]},
    {"name": "dbt", "category": "data", "aliases": ["data build tool"]},
    {"name": "Apache Spark", "category": "data", "aliases": ["spark", "pyspark"]},
    {"name": "BigQuery", "category": "data", "aliases": ["bq", "google bigquery"]},
    {"name": "Snowflake", "category": "data", "aliases": []},

    # Web / Backend
    {"name": "REST APIs", "category": "web", "aliases": ["restful api", "rest", "api development"]},
    {"name": "GraphQL", "category": "web", "aliases": []},
    {"name": "Flask", "category": "web", "aliases": []},
    {"name": "Django", "category": "web", "aliases": []},
    {"name": "FastAPI", "category": "web", "aliases": []},
    {"name": "Node.js", "category": "web", "aliases": ["nodejs", "express.js", "express"]},
    {"name": "Spring Boot", "category": "web", "aliases": ["spring", "spring framework"]},
    {"name": "React", "category": "web", "aliases": ["react.js", "reactjs"]},
    {"name": "Vue.js", "category": "web", "aliases": ["vue", "vuejs"]},
    {"name": "Angular", "category": "web", "aliases": []},
    {"name": "HTML/CSS", "category": "web", "aliases": ["html", "css", "html5", "css3"]},
    {"name": "Microservices", "category": "web", "aliases": ["microservice architecture"]},
    {"name": "WebSockets", "category": "web", "aliases": ["websocket", "real-time communication"]},

    # DevOps / Cloud
    {"name": "Docker", "category": "devops", "aliases": ["containers", "containerization"]},
    {"name": "Kubernetes", "category": "devops", "aliases": ["k8s", "container orchestration"]},
    {"name": "CI/CD", "category": "devops", "aliases": ["continuous integration", "continuous deployment", "github actions", "jenkins"]},
    {"name": "AWS", "category": "cloud", "aliases": ["amazon web services", "ec2", "s3", "lambda"]},
    {"name": "GCP", "category": "cloud", "aliases": ["google cloud", "google cloud platform"]},
    {"name": "Azure", "category": "cloud", "aliases": ["microsoft azure"]},
    {"name": "Terraform", "category": "devops", "aliases": ["iac", "infrastructure as code"]},
    {"name": "Linux", "category": "devops", "aliases": ["bash", "shell scripting", "unix"]},
    {"name": "Monitoring", "category": "devops", "aliases": ["prometheus", "grafana", "logging", "observability"]},

    # Security
    {"name": "Cybersecurity", "category": "security", "aliases": ["information security", "infosec"]},
    {"name": "Network Security", "category": "security", "aliases": ["firewall", "vpn", "network protocols"]},
    {"name": "Penetration Testing", "category": "security", "aliases": ["pen testing", "ethical hacking"]},
    {"name": "Cryptography", "category": "security", "aliases": ["encryption", "hashing"]},
    {"name": "OWASP", "category": "security", "aliases": ["web security", "secure coding"]},

    # Mobile
    {"name": "React Native", "category": "mobile", "aliases": []},
    {"name": "Flutter", "category": "mobile", "aliases": []},
    {"name": "Android Development", "category": "mobile", "aliases": ["android", "android sdk"]},
    {"name": "iOS Development", "category": "mobile", "aliases": ["ios", "xcode", "swiftui"]},

    # Software Engineering
    {"name": "Data Structures", "category": "cs", "aliases": ["dsa", "algorithms", "data structures and algorithms"]},
    {"name": "System Design", "category": "cs", "aliases": ["system architecture", "distributed systems"]},
    {"name": "Design Patterns", "category": "cs", "aliases": ["oop patterns", "software patterns"]},
    {"name": "Git", "category": "cs", "aliases": ["version control", "github", "gitlab"]},
    {"name": "Agile", "category": "cs", "aliases": ["scrum", "kanban", "sprint"]},
    {"name": "Testing", "category": "cs", "aliases": ["unit testing", "integration testing", "pytest", "jest", "qa"]},
    {"name": "Performance Optimization", "category": "cs", "aliases": ["optimization", "profiling", "benchmarking"]},
]

# ─────────────────────────────────────────────
# DOMAINS
# ─────────────────────────────────────────────
DOMAINS = [
    {"name": "Data Science", "description": "Extract insights from data using statistics, ML, and visualization.", "icon": "chart-bar"},
    {"name": "Machine Learning Engineering", "description": "Build, deploy and scale ML systems in production.", "icon": "cpu-chip"},
    {"name": "AI / Deep Learning", "description": "Develop deep neural networks and AI applications.", "icon": "sparkles"},
    {"name": "NLP Engineering", "description": "Build systems that understand and generate human language.", "icon": "chat-bubble-left-right"},
    {"name": "Computer Vision", "description": "Develop systems that interpret and analyze visual data.", "icon": "eye"},
    {"name": "Data Analytics", "description": "Analyze data to inform business decisions.", "icon": "presentation-chart-line"},
    {"name": "Analytics Engineering", "description": "Build data pipelines and analytics infrastructure.", "icon": "circle-stack"},
    {"name": "Backend Development", "description": "Build server-side logic, APIs, and databases.", "icon": "server"},
    {"name": "Frontend Development", "description": "Build user interfaces and web experiences.", "icon": "computer-desktop"},
    {"name": "Full Stack Development", "description": "Build complete web applications end-to-end.", "icon": "code-bracket"},
    {"name": "DevOps Engineering", "description": "Automate deployment, scaling, and operations.", "icon": "arrow-path"},
    {"name": "Cloud Engineering", "description": "Design and manage cloud infrastructure.", "icon": "cloud"},
    {"name": "Cybersecurity", "description": "Protect systems and data from threats.", "icon": "shield-check"},
    {"name": "Mobile App Development", "description": "Build native and cross-platform mobile apps.", "icon": "device-phone-mobile"},
    {"name": "Software Engineering", "description": "Design and build robust software systems.", "icon": "wrench-screwdriver"},
    {"name": "QA / Testing", "description": "Ensure software quality through systematic testing.", "icon": "check-badge"},
    {"name": "Product Engineering", "description": "Bridge product thinking with engineering execution.", "icon": "light-bulb"},
]

# ─────────────────────────────────────────────
# SKILL → DOMAIN MAPPINGS  (skill_name, domain_name, weight, is_required)
# ─────────────────────────────────────────────
MAPPINGS = [
    # Data Science
    ("Python", "Data Science", 0.9, True),
    ("Statistics", "Data Science", 1.0, True),
    ("Machine Learning", "Data Science", 0.9, True),
    ("Pandas", "Data Science", 0.8, True),
    ("NumPy", "Data Science", 0.8, False),
    ("Data Visualization", "Data Science", 0.8, True),
    ("SQL", "Data Science", 0.7, True),
    ("Scikit-learn", "Data Science", 0.7, False),
    ("Feature Engineering", "Data Science", 0.8, True),
    ("Model Evaluation", "Data Science", 0.7, True),
    ("R", "Data Science", 0.5, False),

    # Machine Learning Engineering
    ("Python", "Machine Learning Engineering", 0.9, True),
    ("Machine Learning", "Machine Learning Engineering", 1.0, True),
    ("MLOps", "Machine Learning Engineering", 1.0, True),
    ("Docker", "Machine Learning Engineering", 0.8, True),
    ("REST APIs", "Machine Learning Engineering", 0.7, True),
    ("Scikit-learn", "Machine Learning Engineering", 0.7, True),
    ("Feature Engineering", "Machine Learning Engineering", 0.9, True),
    ("Model Evaluation", "Machine Learning Engineering", 0.8, True),
    ("AWS", "Machine Learning Engineering", 0.6, False),
    ("Kubernetes", "Machine Learning Engineering", 0.6, False),

    # AI / Deep Learning
    ("Python", "AI / Deep Learning", 0.9, True),
    ("Deep Learning", "AI / Deep Learning", 1.0, True),
    ("TensorFlow", "AI / Deep Learning", 0.9, True),
    ("PyTorch", "AI / Deep Learning", 0.9, True),
    ("Keras", "AI / Deep Learning", 0.7, False),
    ("Machine Learning", "AI / Deep Learning", 0.8, True),
    ("NumPy", "AI / Deep Learning", 0.7, False),
    ("Mathematics", "AI / Deep Learning", 0.8, False),
    ("Statistics", "AI / Deep Learning", 0.7, False),
    ("Transformers", "AI / Deep Learning", 0.7, False),

    # NLP Engineering
    ("Python", "NLP Engineering", 0.9, True),
    ("NLP", "NLP Engineering", 1.0, True),
    ("Deep Learning", "NLP Engineering", 0.8, True),
    ("Transformers", "NLP Engineering", 0.9, True),
    ("Machine Learning", "NLP Engineering", 0.7, True),
    ("Statistics", "NLP Engineering", 0.6, False),
    ("TensorFlow", "NLP Engineering", 0.6, False),
    ("PyTorch", "NLP Engineering", 0.6, False),

    # Computer Vision
    ("Python", "Computer Vision", 0.9, True),
    ("Computer Vision", "Computer Vision", 1.0, True),
    ("Deep Learning", "Computer Vision", 0.9, True),
    ("TensorFlow", "Computer Vision", 0.7, True),
    ("PyTorch", "Computer Vision", 0.7, True),
    ("NumPy", "Computer Vision", 0.7, False),
    ("Machine Learning", "Computer Vision", 0.7, True),

    # Data Analytics
    ("SQL", "Data Analytics", 1.0, True),
    ("Data Visualization", "Data Analytics", 0.9, True),
    ("Statistics", "Data Analytics", 0.8, True),
    ("Python", "Data Analytics", 0.7, False),
    ("R", "Data Analytics", 0.6, False),
    ("Excel", "Data Analytics", 0.7, False),
    ("Pandas", "Data Analytics", 0.7, False),

    # Analytics Engineering
    ("SQL", "Analytics Engineering", 1.0, True),
    ("dbt", "Analytics Engineering", 1.0, True),
    ("Python", "Analytics Engineering", 0.8, True),
    ("ETL", "Analytics Engineering", 0.9, True),
    ("BigQuery", "Analytics Engineering", 0.8, False),
    ("Snowflake", "Analytics Engineering", 0.8, False),
    ("Data Visualization", "Analytics Engineering", 0.6, False),

    # Backend Development
    ("Python", "Backend Development", 0.7, False),
    ("Java", "Backend Development", 0.7, False),
    ("Node.js", "Backend Development", 0.7, False),
    ("Go", "Backend Development", 0.6, False),
    ("REST APIs", "Backend Development", 1.0, True),
    ("SQL", "Backend Development", 0.9, True),
    ("NoSQL", "Backend Development", 0.7, False),
    ("Django", "Backend Development", 0.7, False),
    ("Flask", "Backend Development", 0.7, False),
    ("FastAPI", "Backend Development", 0.7, False),
    ("Spring Boot", "Backend Development", 0.7, False),
    ("System Design", "Backend Development", 0.8, True),
    ("Microservices", "Backend Development", 0.7, False),
    ("Docker", "Backend Development", 0.6, False),

    # Frontend Development
    ("JavaScript", "Frontend Development", 1.0, True),
    ("TypeScript", "Frontend Development", 0.8, False),
    ("HTML/CSS", "Frontend Development", 1.0, True),
    ("React", "Frontend Development", 0.9, True),
    ("Vue.js", "Frontend Development", 0.7, False),
    ("Angular", "Frontend Development", 0.7, False),
    ("REST APIs", "Frontend Development", 0.7, True),
    ("Performance Optimization", "Frontend Development", 0.6, False),

    # Full Stack Development
    ("JavaScript", "Full Stack Development", 0.9, True),
    ("HTML/CSS", "Full Stack Development", 0.8, True),
    ("React", "Full Stack Development", 0.7, False),
    ("Node.js", "Full Stack Development", 0.8, True),
    ("REST APIs", "Full Stack Development", 0.9, True),
    ("SQL", "Full Stack Development", 0.8, True),
    ("Docker", "Full Stack Development", 0.6, False),
    ("System Design", "Full Stack Development", 0.7, True),
    ("Python", "Full Stack Development", 0.6, False),

    # DevOps Engineering
    ("Docker", "DevOps Engineering", 1.0, True),
    ("Kubernetes", "DevOps Engineering", 0.9, True),
    ("CI/CD", "DevOps Engineering", 1.0, True),
    ("Linux", "DevOps Engineering", 0.9, True),
    ("Terraform", "DevOps Engineering", 0.8, True),
    ("Monitoring", "DevOps Engineering", 0.8, True),
    ("AWS", "DevOps Engineering", 0.7, False),
    ("Python", "DevOps Engineering", 0.6, False),
    ("Bash Scripting", "DevOps Engineering", 0.7, False),

    # Cloud Engineering
    ("AWS", "Cloud Engineering", 1.0, True),
    ("GCP", "Cloud Engineering", 0.8, False),
    ("Azure", "Cloud Engineering", 0.8, False),
    ("Terraform", "Cloud Engineering", 0.9, True),
    ("Kubernetes", "Cloud Engineering", 0.8, True),
    ("Docker", "Cloud Engineering", 0.7, True),
    ("Linux", "Cloud Engineering", 0.7, True),
    ("Networking", "Cloud Engineering", 0.7, False),
    ("CI/CD", "Cloud Engineering", 0.7, False),

    # Cybersecurity
    ("Cybersecurity", "Cybersecurity", 1.0, True),
    ("Network Security", "Cybersecurity", 0.9, True),
    ("Penetration Testing", "Cybersecurity", 0.8, True),
    ("Cryptography", "Cybersecurity", 0.8, True),
    ("Linux", "Cybersecurity", 0.7, True),
    ("OWASP", "Cybersecurity", 0.8, True),
    ("Python", "Cybersecurity", 0.6, False),

    # Mobile App Development
    ("React Native", "Mobile App Development", 0.8, False),
    ("Flutter", "Mobile App Development", 0.8, False),
    ("Android Development", "Mobile App Development", 0.8, False),
    ("iOS Development", "Mobile App Development", 0.8, False),
    ("JavaScript", "Mobile App Development", 0.6, False),
    ("Dart", "Mobile App Development", 0.7, False),
    ("Kotlin", "Mobile App Development", 0.7, False),
    ("Swift", "Mobile App Development", 0.7, False),
    ("REST APIs", "Mobile App Development", 0.8, True),

    # Software Engineering
    ("Data Structures", "Software Engineering", 1.0, True),
    ("System Design", "Software Engineering", 1.0, True),
    ("Design Patterns", "Software Engineering", 0.9, True),
    ("Python", "Software Engineering", 0.6, False),
    ("Java", "Software Engineering", 0.6, False),
    ("C++", "Software Engineering", 0.6, False),
    ("Git", "Software Engineering", 0.8, True),
    ("Agile", "Software Engineering", 0.7, False),
    ("Testing", "Software Engineering", 0.7, True),
    ("REST APIs", "Software Engineering", 0.7, False),

    # QA / Testing
    ("Testing", "QA / Testing", 1.0, True),
    ("Python", "QA / Testing", 0.7, False),
    ("JavaScript", "QA / Testing", 0.7, False),
    ("Agile", "QA / Testing", 0.8, True),
    ("REST APIs", "QA / Testing", 0.6, False),
    ("CI/CD", "QA / Testing", 0.7, False),
    ("Performance Optimization", "QA / Testing", 0.5, False),

    # Product Engineering
    ("System Design", "Product Engineering", 0.9, True),
    ("REST APIs", "Product Engineering", 0.8, True),
    ("Agile", "Product Engineering", 0.9, True),
    ("Python", "Product Engineering", 0.6, False),
    ("JavaScript", "Product Engineering", 0.6, False),
    ("Data Visualization", "Product Engineering", 0.6, False),
    ("SQL", "Product Engineering", 0.6, False),
    ("Docker", "Product Engineering", 0.5, False),
]

# ─────────────────────────────────────────────
# QUESTIONS (comprehensive, per domain, mixed difficulty)
# ─────────────────────────────────────────────
QUESTIONS = [
    # ── Data Science ──
    {"domain": "Data Science", "skill": "Statistics", "difficulty": "easy",
     "text": "Which measure of central tendency is most resistant to outliers?",
     "a": "Mean", "b": "Median", "c": "Mode", "d": "Variance", "correct": "b",
     "explanation": "The median is not affected by extreme values, unlike the mean."},
    {"domain": "Data Science", "skill": "Statistics", "difficulty": "medium",
     "text": "A p-value of 0.03 with α=0.05 means:",
     "a": "Fail to reject null hypothesis", "b": "Reject null hypothesis",
     "c": "The result is practically significant", "d": "The sample size is too small", "correct": "b",
     "explanation": "Since p (0.03) < α (0.05), we reject the null hypothesis."},
    {"domain": "Data Science", "skill": "Machine Learning", "difficulty": "medium",
     "text": "What problem does regularization in ML primarily solve?",
     "a": "Underfitting", "b": "Overfitting", "c": "Data imbalance", "d": "Missing values", "correct": "b",
     "explanation": "Regularization (L1/L2) penalizes model complexity to reduce overfitting."},
    {"domain": "Data Science", "skill": "Feature Engineering", "difficulty": "hard",
     "text": "When should you apply log transformation to a feature?",
     "a": "When it is normally distributed", "b": "When it has a skewed distribution",
     "c": "When it is categorical", "d": "When it has missing values", "correct": "b",
     "explanation": "Log transforms reduce the effect of skewness and compress outliers."},
    {"domain": "Data Science", "skill": "Model Evaluation", "difficulty": "medium",
     "text": "Which metric is best for imbalanced classification problems?",
     "a": "Accuracy", "b": "F1 Score", "c": "Mean Squared Error", "d": "R-squared", "correct": "b",
     "explanation": "F1 balances precision and recall, making it better for imbalanced classes."},

    # ── Machine Learning Engineering ──
    {"domain": "Machine Learning Engineering", "skill": "MLOps", "difficulty": "medium",
     "text": "What is model drift in production ML systems?",
     "a": "The model file becoming corrupted", "b": "Degradation in model performance over time due to changing data distributions",
     "c": "Slow prediction latency", "d": "High memory usage by the model", "correct": "b",
     "explanation": "Drift occurs when real-world data evolves away from training distribution."},
    {"domain": "Machine Learning Engineering", "skill": "Machine Learning", "difficulty": "hard",
     "text": "In a Random Forest, what is the purpose of feature subsampling at each split?",
     "a": "Speed up training", "b": "Reduce memory usage",
     "c": "Decorrelate trees to reduce variance", "d": "Handle missing data", "correct": "c",
     "explanation": "Sampling features at each split ensures trees are diverse, lowering ensemble variance."},
    {"domain": "Machine Learning Engineering", "skill": "Docker", "difficulty": "easy",
     "text": "What does a Dockerfile's EXPOSE instruction do?",
     "a": "Opens a port on the host machine", "b": "Documents which port the container listens on",
     "c": "Makes the container publicly accessible", "d": "Creates a firewall rule", "correct": "b",
     "explanation": "EXPOSE is documentation only; actual port mapping is done with -p in docker run."},
    {"domain": "Machine Learning Engineering", "skill": "REST APIs", "difficulty": "medium",
     "text": "What HTTP status code indicates a resource was successfully created?",
     "a": "200", "b": "201", "c": "204", "d": "301", "correct": "b",
     "explanation": "201 Created is the standard response for successful POST resource creation."},

    # ── AI / Deep Learning ──
    {"domain": "AI / Deep Learning", "skill": "Deep Learning", "difficulty": "easy",
     "text": "What is the role of an activation function in a neural network?",
     "a": "Initialize weights", "b": "Introduce non-linearity", "c": "Compute the loss", "d": "Normalize inputs", "correct": "b",
     "explanation": "Without non-linear activations, stacked linear layers collapse to one linear transformation."},
    {"domain": "AI / Deep Learning", "skill": "Deep Learning", "difficulty": "medium",
     "text": "What is the vanishing gradient problem?",
     "a": "Gradients become NaN during training", "b": "Gradients shrink exponentially through layers, stalling training",
     "c": "The learning rate becomes too large", "d": "Loss plateaus at a high value", "correct": "b",
     "explanation": "Sigmoid/Tanh saturate, producing tiny gradients that can't propagate to early layers."},
    {"domain": "AI / Deep Learning", "skill": "TensorFlow", "difficulty": "medium",
     "text": "In TensorFlow, what does `tf.GradientTape` do?",
     "a": "Records operations for automatic differentiation", "b": "Saves model checkpoints",
     "c": "Plots training curves", "d": "Quantizes model weights", "correct": "a",
     "explanation": "GradientTape records computations inside its context to allow gradient computation."},
    {"domain": "AI / Deep Learning", "skill": "Deep Learning", "difficulty": "hard",
     "text": "Batch Normalization normalizes activations across:",
     "a": "The entire dataset", "b": "Each feature across the current mini-batch",
     "c": "Each sample independently", "d": "All layers simultaneously", "correct": "b",
     "explanation": "BN normalizes each feature dimension to zero mean, unit variance within the mini-batch."},

    # ── NLP Engineering ──
    {"domain": "NLP Engineering", "skill": "NLP", "difficulty": "easy",
     "text": "What does TF-IDF measure?",
     "a": "Term frequency only", "b": "The importance of a word in a document relative to a corpus",
     "c": "Sentence sentiment", "d": "Word embedding distance", "correct": "b",
     "explanation": "TF-IDF balances how often a word appears in a document vs. how rare it is in the corpus."},
    {"domain": "NLP Engineering", "skill": "Transformers", "difficulty": "medium",
     "text": "What is the key innovation in the Transformer architecture?",
     "a": "Recurrent connections", "b": "Convolutional filters",
     "c": "Self-attention mechanism", "d": "Residual blocks", "correct": "c",
     "explanation": "Self-attention allows the model to weigh all token relationships in parallel."},
    {"domain": "NLP Engineering", "skill": "NLP", "difficulty": "hard",
     "text": "What is the purpose of positional encoding in Transformers?",
     "a": "Normalize embeddings", "b": "Inject sequence order information since attention is permutation-invariant",
     "c": "Reduce embedding dimensions", "d": "Handle out-of-vocabulary tokens", "correct": "b",
     "explanation": "Without positional encoding, a Transformer treats token sequences as unordered sets."},

    # ── Computer Vision ──
    {"domain": "Computer Vision", "skill": "Computer Vision", "difficulty": "easy",
     "text": "What is convolution in the context of CNNs?",
     "a": "Matrix multiplication of the full image", "b": "Applying a learnable filter to local image patches",
     "c": "Resizing the image", "d": "Converting RGB to grayscale", "correct": "b",
     "explanation": "Convolution slides a kernel over the image to detect local spatial features."},
    {"domain": "Computer Vision", "skill": "Deep Learning", "difficulty": "medium",
     "text": "What does max pooling do in a CNN?",
     "a": "Applies ReLU to each pixel", "b": "Averages adjacent pixels",
     "c": "Takes the maximum value in each pooling window", "d": "Normalizes feature maps", "correct": "c",
     "explanation": "Max pooling reduces spatial dimensions while retaining the most prominent activations."},
    {"domain": "Computer Vision", "skill": "Computer Vision", "difficulty": "hard",
     "text": "In object detection, what does Intersection over Union (IoU) measure?",
     "a": "Classification accuracy", "b": "Overlap between predicted and ground-truth bounding boxes",
     "c": "Keypoint localization error", "d": "Feature map resolution", "correct": "b",
     "explanation": "IoU = area of intersection / area of union for predicted vs. true boxes."},

    # ── Data Analytics ──
    {"domain": "Data Analytics", "skill": "SQL", "difficulty": "easy",
     "text": "Which SQL clause is used to filter rows after aggregation?",
     "a": "WHERE", "b": "HAVING", "c": "FILTER", "d": "GROUP BY", "correct": "b",
     "explanation": "HAVING filters groups after GROUP BY, while WHERE filters rows before aggregation."},
    {"domain": "Data Analytics", "skill": "Statistics", "difficulty": "medium",
     "text": "What does correlation measure?",
     "a": "Causal relationship between variables", "b": "Strength and direction of a linear relationship",
     "c": "Variance of a distribution", "d": "Effect size of a treatment", "correct": "b",
     "explanation": "Correlation (r) ranges from -1 to +1 and measures linear association, not causation."},
    {"domain": "Data Analytics", "skill": "Data Visualization", "difficulty": "easy",
     "text": "Which chart type is best for showing distribution of a continuous variable?",
     "a": "Pie chart", "b": "Histogram", "c": "Bar chart", "d": "Line chart", "correct": "b",
     "explanation": "Histograms bin continuous data to show frequency distribution shape."},

    # ── Analytics Engineering ──
    {"domain": "Analytics Engineering", "skill": "dbt", "difficulty": "medium",
     "text": "What is the primary purpose of dbt (data build tool)?",
     "a": "Real-time data streaming", "b": "Transform raw data in a warehouse using SQL with version control and testing",
     "c": "Visualize dashboards", "d": "Manage Kubernetes clusters", "correct": "b",
     "explanation": "dbt lets analysts write modular SQL transformations with software engineering best practices."},
    {"domain": "Analytics Engineering", "skill": "ETL", "difficulty": "medium",
     "text": "What distinguishes ELT from ETL?",
     "a": "ELT transforms data before loading", "b": "ELT loads raw data first then transforms in the warehouse",
     "c": "ELT is only used with cloud databases", "d": "ELT skips the extraction step", "correct": "b",
     "explanation": "Modern cloud warehouses are powerful enough to transform after loading, enabling ELT patterns."},

    # ── Backend Development ──
    {"domain": "Backend Development", "skill": "REST APIs", "difficulty": "easy",
     "text": "What HTTP method should be used to partially update a resource?",
     "a": "PUT", "b": "PATCH", "c": "POST", "d": "UPDATE", "correct": "b",
     "explanation": "PATCH is for partial updates; PUT replaces the entire resource."},
    {"domain": "Backend Development", "skill": "SQL", "difficulty": "medium",
     "text": "What is an index in a relational database?",
     "a": "A copy of the entire table", "b": "A data structure that improves query lookup speed",
     "c": "A foreign key constraint", "d": "A stored procedure", "correct": "b",
     "explanation": "Indexes allow the DB engine to find rows without scanning every row in the table."},
    {"domain": "Backend Development", "skill": "System Design", "difficulty": "hard",
     "text": "Which consistency model does Amazon DynamoDB offer by default?",
     "a": "Strong consistency", "b": "Eventual consistency",
     "c": "Causal consistency", "d": "Linearizability", "correct": "b",
     "explanation": "DynamoDB defaults to eventual consistency; strong reads are available but cost more RCUs."},

    # ── Frontend Development ──
    {"domain": "Frontend Development", "skill": "JavaScript", "difficulty": "easy",
     "text": "What does the `===` operator check in JavaScript?",
     "a": "Value equality only", "b": "Value and type equality",
     "c": "Reference equality", "d": "Deep equality", "correct": "b",
     "explanation": "=== (strict equality) checks both value and type without coercion."},
    {"domain": "Frontend Development", "skill": "React", "difficulty": "medium",
     "text": "What is the purpose of React's `useEffect` hook?",
     "a": "Manage component state", "b": "Perform side effects after render",
     "c": "Memoize expensive computations", "d": "Forward refs to DOM elements", "correct": "b",
     "explanation": "useEffect runs after every render by default, used for data fetching, subscriptions, etc."},
    {"domain": "Frontend Development", "skill": "HTML/CSS", "difficulty": "easy",
     "text": "What does the CSS `box-sizing: border-box` property do?",
     "a": "Adds a border to all elements", "b": "Includes padding and border in the element's total width/height",
     "c": "Removes default margins", "d": "Enables flexbox layout", "correct": "b",
     "explanation": "border-box makes sizing intuitive: padding and border don't add to declared width/height."},

    # ── Full Stack Development ──
    {"domain": "Full Stack Development", "skill": "Node.js", "difficulty": "medium",
     "text": "What is the event loop in Node.js?",
     "a": "A thread pool for CPU tasks", "b": "A mechanism to handle asynchronous callbacks without blocking",
     "c": "A garbage collection algorithm", "d": "A package manager feature", "correct": "b",
     "explanation": "Node's event loop enables non-blocking I/O by offloading operations and executing callbacks."},
    {"domain": "Full Stack Development", "skill": "System Design", "difficulty": "hard",
     "text": "What is the CAP theorem in distributed systems?",
     "a": "Systems can guarantee Consistency, Availability, and Partition tolerance simultaneously",
     "b": "Systems can only guarantee two of: Consistency, Availability, Partition tolerance",
     "c": "Database transactions must be ACID compliant",
     "d": "Caching improves all three properties", "correct": "b",
     "explanation": "CAP theorem proves no distributed system can guarantee all three properties simultaneously."},

    # ── DevOps Engineering ──
    {"domain": "DevOps Engineering", "skill": "Docker", "difficulty": "easy",
     "text": "What is the difference between a Docker image and a container?",
     "a": "They are the same thing", "b": "An image is a blueprint; a container is a running instance",
     "c": "A container is read-only; an image is mutable", "d": "Images run in the cloud; containers run locally", "correct": "b",
     "explanation": "An image is immutable layers of filesystem; containers are writable, running instances of images."},
    {"domain": "DevOps Engineering", "skill": "Kubernetes", "difficulty": "medium",
     "text": "What is a Kubernetes Pod?",
     "a": "A virtual machine", "b": "The smallest deployable unit containing one or more containers",
     "c": "A load balancer", "d": "A storage volume", "correct": "b",
     "explanation": "Pods are the atomic scheduling unit in Kubernetes; containers in a pod share network and storage."},
    {"domain": "DevOps Engineering", "skill": "CI/CD", "difficulty": "medium",
     "text": "What is the key difference between Continuous Delivery and Continuous Deployment?",
     "a": "They are identical", "b": "Continuous Deployment automatically releases to production; Delivery requires manual approval",
     "c": "Continuous Delivery is faster", "d": "Continuous Deployment skips testing", "correct": "b",
     "explanation": "CD (Delivery) requires a human to click deploy; CD (Deployment) is fully automated end-to-end."},

    # ── Cloud Engineering ──
    {"domain": "Cloud Engineering", "skill": "AWS", "difficulty": "easy",
     "text": "What is Amazon S3 primarily used for?",
     "a": "Running virtual machines", "b": "Scalable object storage",
     "c": "Managed relational databases", "d": "DNS management", "correct": "b",
     "explanation": "S3 (Simple Storage Service) stores objects (files) at any scale with high durability."},
    {"domain": "Cloud Engineering", "skill": "Terraform", "difficulty": "medium",
     "text": "What does `terraform plan` do?",
     "a": "Applies infrastructure changes immediately", "b": "Shows a preview of changes without applying them",
     "c": "Destroys all resources", "d": "Initializes the Terraform directory", "correct": "b",
     "explanation": "terraform plan shows what changes will be made, allowing review before `terraform apply`."},

    # ── Cybersecurity ──
    {"domain": "Cybersecurity", "skill": "Cryptography", "difficulty": "easy",
     "text": "What is the purpose of a hash function in security?",
     "a": "Encrypt data for transmission", "b": "Produce a fixed-size fingerprint of data; irreversible",
     "c": "Generate private keys", "d": "Compress files", "correct": "b",
     "explanation": "Hashes are one-way: you can verify integrity but cannot reverse them to get original data."},
    {"domain": "Cybersecurity", "skill": "OWASP", "difficulty": "medium",
     "text": "What is SQL Injection?",
     "a": "A technique to speed up database queries", "b": "Inserting malicious SQL into an input field to manipulate the database",
     "c": "Encrypting database connections", "d": "A method to backup SQL databases", "correct": "b",
     "explanation": "SQL injection exploits insufficient input sanitization to execute arbitrary SQL commands."},
    {"domain": "Cybersecurity", "skill": "Network Security", "difficulty": "hard",
     "text": "What does a SYN flood attack exploit?",
     "a": "Weak encryption keys", "b": "The TCP three-way handshake, exhausting server connection resources",
     "c": "SQL injection vulnerabilities", "d": "DNS cache poisoning", "correct": "b",
     "explanation": "Attackers send many SYN packets without completing handshakes, consuming server resources."},

    # ── Mobile App Development ──
    {"domain": "Mobile App Development", "skill": "React Native", "difficulty": "easy",
     "text": "What is the main advantage of React Native over native development?",
     "a": "Better performance", "b": "Write once, run on both iOS and Android",
     "c": "Access to more device APIs", "d": "Smaller app size", "correct": "b",
     "explanation": "React Native enables cross-platform development from a single JavaScript codebase."},
    {"domain": "Mobile App Development", "skill": "Flutter", "difficulty": "medium",
     "text": "What language is Flutter built with?",
     "a": "JavaScript", "b": "Kotlin", "c": "Dart", "d": "Swift", "correct": "c",
     "explanation": "Flutter uses Dart, Google's compiled language optimized for UI development."},

    # ── Software Engineering ──
    {"domain": "Software Engineering", "skill": "Data Structures", "difficulty": "easy",
     "text": "What is the time complexity of searching in a hash table (average case)?",
     "a": "O(n)", "b": "O(log n)", "c": "O(1)", "d": "O(n log n)", "correct": "c",
     "explanation": "Hash tables compute the bucket index directly, giving O(1) average lookup."},
    {"domain": "Software Engineering", "skill": "Design Patterns", "difficulty": "medium",
     "text": "What problem does the Observer design pattern solve?",
     "a": "Object creation", "b": "Notifying multiple objects about state changes in another object",
     "c": "Interface adaptation", "d": "Resource pooling", "correct": "b",
     "explanation": "Observer decouples the subject from its dependents, enabling event-driven communication."},
    {"domain": "Software Engineering", "skill": "System Design", "difficulty": "hard",
     "text": "What is consistent hashing used for in distributed systems?",
     "a": "Password hashing", "b": "Minimizing key remapping when nodes are added/removed from a cluster",
     "c": "Load balancing HTTP requests", "d": "Encrypting cache data", "correct": "b",
     "explanation": "Consistent hashing ensures only k/n keys are remapped when a node is added (k=keys, n=nodes)."},

    # ── QA / Testing ──
    {"domain": "QA / Testing", "skill": "Testing", "difficulty": "easy",
     "text": "What is a unit test?",
     "a": "Testing the entire application end-to-end", "b": "Testing the smallest isolated piece of code",
     "c": "Testing API endpoints", "d": "Performance testing under load", "correct": "b",
     "explanation": "Unit tests isolate and verify individual functions/methods in isolation."},
    {"domain": "QA / Testing", "skill": "Testing", "difficulty": "medium",
     "text": "What is test-driven development (TDD)?",
     "a": "Writing tests after the code is complete", "b": "Writing tests before writing the implementation code",
     "c": "Using automated tools to generate tests", "d": "Testing only critical paths", "correct": "b",
     "explanation": "TDD follows Red-Green-Refactor: write failing test, write code to pass, then refactor."},

    # ── Product Engineering ──
    {"domain": "Product Engineering", "skill": "Agile", "difficulty": "easy",
     "text": "In Scrum, what is a sprint?",
     "a": "A team meeting", "b": "A time-boxed iteration (typically 2 weeks) to deliver working software",
     "c": "A deployment pipeline", "d": "A backlog grooming session", "correct": "b",
     "explanation": "Sprints are fixed-length iterations that produce a potentially shippable product increment."},
    {"domain": "Product Engineering", "skill": "System Design", "difficulty": "medium",
     "text": "What is a feature flag?",
     "a": "A bug report", "b": "A mechanism to enable/disable features without redeploying code",
     "c": "A type of API authentication", "d": "A sprint planning tool", "correct": "b",
     "explanation": "Feature flags decouple deployment from release, enabling gradual rollouts and A/B tests."},
]


def seed(app):
    """Seed the database with all initial data."""
    with app.app_context():
        # Skills
        skill_map = {}
        for s in SKILLS:
            existing = Skill.query.filter_by(name=s["name"]).first()
            if not existing:
                skill = Skill(name=s["name"], category=s["category"],
                              aliases=json.dumps(s.get("aliases", [])))
                db.session.add(skill)
                db.session.flush()
                skill_map[s["name"]] = skill
            else:
                skill_map[s["name"]] = existing

        # Domains
        domain_map = {}
        for d in DOMAINS:
            existing = Domain.query.filter_by(name=d["name"]).first()
            if not existing:
                dom = Domain(name=d["name"], description=d["description"], icon=d["icon"])
                db.session.add(dom)
                db.session.flush()
                domain_map[d["name"]] = dom
            else:
                domain_map[d["name"]] = existing

        # Mappings
        for (sname, dname, weight, required) in MAPPINGS:
            s = skill_map.get(sname)
            d = domain_map.get(dname)
            if s and d:
                exists = SkillDomainMap.query.filter_by(skill_id=s.id, domain_id=d.id).first()
                if not exists:
                    db.session.add(SkillDomainMap(skill_id=s.id, domain_id=d.id,
                                                   weight=weight, is_required=required))

        # Questions
        for q in QUESTIONS:
            dom = domain_map.get(q["domain"])
            if not dom:
                continue
            skill = skill_map.get(q.get("skill"))
            exists = Question.query.filter_by(text=q["text"]).first()
            if not exists:
                db.session.add(Question(
                    domain_id=dom.id,
                    skill_id=skill.id if skill else None,
                    text=q["text"],
                    option_a=q["a"], option_b=q["b"],
                    option_c=q["c"], option_d=q["d"],
                    correct_option=q["correct"],
                    difficulty=q["difficulty"],
                    explanation=q.get("explanation", "")
                ))

        db.session.commit()
        print("✅ Database seeded successfully.")
