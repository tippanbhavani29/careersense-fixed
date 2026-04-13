#!/usr/bin/env python3
"""
CODE EXAMPLES - CareerBuddy AI Implementation
Quick reference guide for developers
"""

# ============================================================================
# 1. MESSAGE SENDING & DISPLAY
# ============================================================================

# FRONTEND JAVASCRIPT:
# In templates/buddy/chat.html

async function sendMessage() {
    const text = inputEl.value.trim();
    if (!text || !sessionId) return;
    
    inputEl.value = '';
    inputEl.style.height = 'auto';
    sendBtn.disabled = true;

    # Display user message immediately
    appendMessage('user', text);
    
    # Extract skills from user's message
    extractSkillsFromMessage(text);
    
    # Show typing indicator
    showTyping();

    # Send to backend
    const res = await fetch('/buddy/message', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({session_id: sessionId, text})
    });
    
    const data = await res.json();
    hideTyping();
    sendBtn.disabled = false;

    # Update phase and display response
    currentPhase = data.phase;
    updatePhaseBadge(currentPhase);
    updatePhaseTracker(currentPhase);
    
    if (data.reply) appendMessage('buddy', data.reply);


# ============================================================================
# 2. SKILL EXTRACTION
# ============================================================================

# FRONTEND JAVASCRIPT:

function extractSkillsFromMessage(text) {
    # Define skill keywords
    const skillKeywords = {
        'Python': ['python', 'py', 'flask', 'django'],
        'Java': ['java', 'spring'],
        'JavaScript': ['javascript', 'js', 'react', 'vue', 'node'],
        'SQL': ['sql', 'database', 'postgres', 'mysql'],
        'Machine Learning': ['ml', 'machine learning', 'scikit', 'tensorflow', 'pytorch'],
        'Data Science': ['data science', 'data analyst', 'statistics'],
        'Web Development': ['web', 'html', 'css', 'frontend', 'backend'],
        'DevOps': ['devops', 'docker', 'kubernetes', 'ci/cd'],
        'Cloud': ['aws', 'azure', 'gcp', 'cloud'],
        'AI': ['ai', 'artificial intelligence', 'deep learning', 'nlp'],
    };
    
    const detected = [];
    const lowerText = text.toLowerCase();
    
    # Find matching skills
    for (const [skill, keywords] of Object.entries(skillKeywords)) {
        for (const keyword of keywords) {
            if (lowerText.includes(keyword)) {
                if (!extractedSkills.includes(skill)) {
                    detected.push(skill);
                }
                break;
            }
        }
    }
    
    # Update global skills array
    if (detected.length > 0) {
        extractedSkills = [...new Set([...extractedSkills, ...detected])];
        updateDetectedSkillsUI();
    }
}

# Update the sidebar UI with detected skills
function updateDetectedSkillsUI() {
    if (!skillsPanel) return;
    
    const skillSet = new Set(extractedSkills);
    skillsPanel.innerHTML = '';
    
    if (skillSet.size === 0) {
        skillsPanel.innerHTML = '<span style="color:var(--muted);font-size:.8rem;">Detected as you chat...</span>';
    } else {
        skillSet.forEach(skill => {
            const tag = document.createElement('span');
            tag.style.cssText = 'padding:4px 10px;border-radius:20px;background:rgba(59,130,246,.12);color:#60A5FA;font-size:.75rem;border:1px solid rgba(59,130,246,.2);display:inline-block;margin:2px;';
            tag.textContent = skill;
            skillsPanel.appendChild(tag);
        });
    }
    
    # Update skill count in sidebar title
    const sidebar = document.querySelector('#skillsSidebar .sidebar-card-title');
    if (sidebar && skillSet.size > 0) {
        const count = skillSet.size;
        sidebar.innerHTML = `🛠️ Detected Skills <span style="font-size:.7rem;color:var(--muted);margin-left:4px;">${count}</span>`;
    }
}


# ============================================================================
# 3. JOURNEY TRACKER UPDATES
# ============================================================================

# FRONTEND JAVASCRIPT:

# Update the 5-step journey tracker
function updatePhaseTracker(phase) {
    # Phases in order
    const order = ['chat', 'domain_select', 'test', 'reality_check', 'roadmap'];
    const idx = order.indexOf(phase);
    
    const steps = document.querySelectorAll('.phase-step');
    steps.forEach((el, i) => {
        # Remove old classes
        el.classList.remove('done', 'active', 'pending');
        
        # Add appropriate class
        if (i < idx) {
            # Mark as completed
            el.classList.add('done');
            const icon = el.querySelector('.phase-step-icon');
            if (icon) {
                icon.style.transition = 'all 0.3s ease';
                icon.textContent = '✓';  # Checkmark
            }
        } else if (i === idx) {
            # Mark as active with animation
            el.classList.add('active');
            el.style.transform = 'translateX(2px)';
            setTimeout(() => el.style.transform = 'translateX(0)', 300);
        } else {
            # Mark as pending
            el.classList.add('pending');
        }
    });
}

# EXAMPLE FLOW:
# Phase: 'chat' → Step 1 active, Steps 2-5 pending
# Phase: 'domain_select' → Step 1 ✓, Step 2 active, Steps 3-5 pending
# Phase: 'test' → Steps 1-2 ✓, Step 3 active, Steps 4-5 pending
# Phase: 'roadmap' → Steps 1-4 ✓, Step 5 active
# Phase: 'done' → All steps ✓


# ============================================================================
# 4. MESSAGE RENDERING
# ============================================================================

# FRONTEND JAVASCRIPT:

# Simple markdown-like rendering
function renderText(raw) {
    return raw
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')  # Bold
        .replace(/\*(.*?)\*/g, '<em>$1</em>')              # Italic
        .replace(/\n/g, '<br>');                            # Line breaks
}

# Create and display message
function appendMessage(role, text) {
    const wrap = document.createElement('div');
    wrap.className = `msg ${role}`;
    
    # Create avatar
    const msgAvatar = document.createElement('div');
    msgAvatar.className = 'msg-avatar';
    if (role === 'buddy') {
        msgAvatar.textContent = '🧠';
    } else {
        msgAvatar.innerHTML = `<span style="font-size:.75rem;font-weight:700">${document.getElementById('userName').value || 'U'}</span>`;
        msgAvatar.style.background = 'linear-gradient(135deg,#3B82F6,#06B6D4)';
        msgAvatar.style.color = '#fff';
    }
    
    # Create message bubble
    const msgBubble = document.createElement('div');
    msgBubble.className = 'msg-bubble';
    msgBubble.innerHTML = renderText(text);  # Render markdown
    
    wrap.appendChild(msgAvatar);
    wrap.appendChild(msgBubble);
    
    # Insert before typing indicator
    messagesEl.insertBefore(wrap, document.getElementById('typingMsg'));
    scrollToBottom();
}


# ============================================================================
# 5. BACKEND - NEW ENDPOINT
# ============================================================================

# BACKEND PYTHON:
# In routes/buddy.py

@buddy_bp.route('/session-data/<int:session_id>')
@login_required
def session_data(session_id):
    """Get session data including extracted skills and phase info"""
    session = BuddySession.query.filter_by(
        id=session_id, user_id=current_user.id
    ).first()
    
    if not session:
        return jsonify({"error": "Session not found"}), 404
    
    # Extract skills from database
    extracted_skills = json.loads(session.extracted_skills or '[]')
    
    return jsonify({
        "extracted_skills": extracted_skills,
        "phase": session.phase,
        "chosen_domain": session.chosen_domain,
        "chat_history": json.loads(session.chat_history or '[]')
    })


# ============================================================================
# 6. DASHBOARD INTEGRATION
# ============================================================================

# BACKEND PYTHON:
# In routes/main.py

def _compute_next_action(user, user_skills, latest_result):
    """Determine what action to suggest to user"""
    
    # New users: Suggest CareerBuddy chat
    if not user_skills:
        return {
            "type": "buddy",
            "message": "Chat with CareerBuddy AI to discover your skills and find your perfect career path",
            "url": url_for('buddy.index'),
            "label": "Start Career Discovery 🧠"
        }
    
    # Users with skills but no test: Take assessment
    if not latest_result:
        return {
            "type": "assessment",
            "message": "Take your first assessment to benchmark your knowledge",
            "url": url_for('main.start_assessment'),
            "label": "Take Assessment"
        }
    
    # Users with results but no roadmap: Generate roadmap
    roadmap = Roadmap.query.filter_by(user_id=user.id).first()
    if not roadmap:
        return {
            "type": "roadmap",
            "message": "Generate a personalized learning roadmap",
            "url": url_for('main.roadmap'),
            "label": "Get Roadmap"
        }
    
    # Users with everything: Continue learning
    return {
        "type": "progress",
        "message": "Continue your learning roadmap",
        "url": url_for('main.roadmap'),
        "label": "View Roadmap"
    }

# FRONTEND HTML:
# In templates/dashboard.html

<p>
    {% if next_action.type == 'buddy' %}
        Chat with CareerBuddy AI to discover your skills and find your perfect career path.
    {% elif next_action.type == 'skills' %}
        Ready to start? Add your skills to unlock personalized insights.
    {% elif next_action.type == 'assessment' %}
        You have {{ skill_names|length }} skill{{ 's' if skill_names|length != 1 }}. Take an assessment to benchmark yourself.
    {% elif next_action.type == 'roadmap' %}
        Assessment complete! Generate your personalized learning roadmap.
    {% else %}
        Keep going — you're making great progress on your career path.
    {% endif %}
</p>
<a href="{{ next_action.url }}" class="btn btn-primary">{{ next_action.label }} →</a>


# ============================================================================
# 7. CONVERSATION FLOW (Backend Logic)
# ============================================================================

# BACKEND PYTHON:
# In services/chatbot/buddy_engine.py

def process_message(session: BuddySession, user_text: str) -> dict:
    """Main message processor"""
    
    history = json.loads(session.chat_history or '[]')
    skills = json.loads(session.extracted_skills or '[]')
    interests = json.loads(session.extracted_interests or '[]')
    
    # Add user message to history
    history.append({"role": "user", "text": user_text, "ts": datetime.utcnow().isoformat()})
    
    reply = ""
    extra = {}
    phase = session.phase
    
    # PHASE 1: chat (6 turns of conversation)
    if phase == PHASE_CHAT:
        user_turns = [h for h in history if h['role'] == 'user']
        turn = len(user_turns)
        
        if turn == 1:
            # Extract name
            name = extract_name(user_text)
            reply = STAGE_QUESTIONS[0].replace("{name}", name)
        elif turn == 2:
            # Extract interests and skills
            interests.append(user_text)
            new_skills = extract_skills_from_text(user_text)
            skills = list(set(skills + new_skills))
            reply = STAGE_QUESTIONS[1]
        # ... continue through turns 3-5
        elif turn >= 6:
            # All info gathered, suggest domains
            top5 = get_top_5_domains(skills, " ".join(interests))
            phase = PHASE_DOMAIN_SELECT
            extra = {"domains": top5}
    
    # PHASE 2: domain_select
    elif phase == PHASE_DOMAIN_SELECT:
        # Extract chosen domain and rating
        # Generate test questions
        # Transition to test phase
        pass
    
    # PHASE 3: test
    elif phase == PHASE_TEST:
        # Score test answers
        # Calculate results
        # Transition to reality check
        pass
    
    # PHASE 4: reality_check
    elif phase == PHASE_REALITY_CHECK:
        # Generate roadmap
        # Transition to roadmap phase
        pass
    
    # PHASE 5: roadmap
    elif phase == PHASE_ROADMAP:
        # Mark session done
        phase = PHASE_DONE
    
    # Save all changes to database
    session.chat_history = json.dumps(history)
    session.extracted_skills = json.dumps(skills)
    session.extracted_interests = json.dumps(interests)
    session.phase = phase
    session.updated_at = datetime.utcnow()
    db.session.commit()
    
    return {"reply": reply, "phase": phase, "extra": extra}


# ============================================================================
# 8. TESTING EXAMPLES
# ============================================================================

# TEST USER INTERACTION:

# 1. User sends: "Hi, I'm interested in data science"
#    → extractSkillsFromMessage() detects: ["Data Science"]
#    → updateDetectedSkillsUI() shows: [Data Science]

# 2. User sends: "I know Python and SQL"
#    → extractSkillsFromMessage() detects: ["Python", "SQL"]
#    → updateDetectedSkillsUI() shows: [Data Science, Python, SQL]

# 3. After 6 turns, bot suggests 5 domains
#    → updatePhaseTracker('domain_select') highlights step 2

# 4. User selects domain + rates confidence (5/5)
#    → updatePhaseTracker('test') marks step 2 as ✓, highlights step 3

# 5. User completes 15 questions
#    → Backend scores: 78%
#    → updatePhaseTracker('reality_check') marks step 3 as ✓, highlights step 4

# 6. User reviews reality check and generates roadmap
#    → updatePhaseTracker('roadmap') marks step 4 as ✓, highlights step 5

# 7. Session complete
#    → updatePhaseTracker('done') marks step 5 as ✓
#    → All 5 steps show checkmarks


# ============================================================================
# END OF CODE EXAMPLES
# ============================================================================
