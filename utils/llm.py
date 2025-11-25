import os
from groq import Groq
import json
import re

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# Only use ACTIVE Groq models (verified working as of Nov 2024)
PRIMARY_MODEL = "llama-3.3-70b-versatile"  # Best quality
FALLBACK_MODEL = "llama-3.1-8b-instant"    # Fast backup

def call_llm(prompt, temperature=0.7, max_tokens=1500):
    """Unified LLM call function with automatic fallback"""
    # Try primary model first
    try:
        response = client.chat.completions.create(
            model=PRIMARY_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature,
            max_tokens=max_tokens
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        print(f"Primary model error: {e}")
        
        # Fallback to faster model
        try:
            response = client.chat.completions.create(
                model=FALLBACK_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature,
                max_tokens=max_tokens
            )
            return response.choices[0].message.content.strip()
        except Exception as e2:
            print(f"Fallback model error: {e2}")
            return ""

def parse_json_safe(text):
    """Safely extract JSON from LLM response"""
    if not text:
        return None
    
    try:
        # Remove markdown code blocks
        text = re.sub(r'```json\s*', '', text)
        text = re.sub(r'```\s*', '', text)
        text = text.strip()
        
        # Try to parse
        return json.loads(text)
    except:
        # Fallback: extract JSON manually
        try:
            start = text.find('{')
            end = text.rfind('}') + 1
            if start != -1 and end > start:
                return json.loads(text[start:end])
        except:
            return None

# ---------------------------------------------------------
# Resume Parsing
# ---------------------------------------------------------
def parse_resume(text):
    """Extract key information from resume using advanced prompting"""
    
    prompt = f"""You are an expert resume analyzer. Extract information from this resume.

<resume>
{text[:3000]}
</resume>

Instructions:
1. Extract the candidate's full name (look in header/contact section)
2. Identify 5-7 KEY HIGHLIGHTS that demonstrate value:
   - Quantifiable achievements with metrics
   - Leadership experience
   - Technical skills and certifications
   - Major projects with impact
   - Awards and recognition

Return ONLY valid JSON in this exact format:
{{
    "name": "Full Name",
    "highlights": "Paragraph format summarizing the 5-7 key highlights"
}}

JSON Response:"""

    response = call_llm(prompt, temperature=0.3, max_tokens=500)
    data = parse_json_safe(response)
    
    if data:
        return data.get("name", "Candidate"), data.get("highlights", "")
    return "Candidate", ""

# ---------------------------------------------------------
# Question Generation - Opening
# ---------------------------------------------------------
# ---------------------------------------------------------
# Question Generation - Opening (Role-aware, adaptive)
# ---------------------------------------------------------
def generate_opening_question(role, experience, resume_highlights, jd):
    """
    Generate a role-aware opening question (1-2 sentences).
    Behavior:
      - Uses role, seniority (experience), resume highlights and JD.
      - Chooses an appropriate tone (technical / behavioral / hybrid).
      - Avoids generic "tell me about yourself".
      - Keeps the question short and conversation-friendly.
    Returns a single string (the question).
    """
    # Normalize empty fields
    role_text = role or "the role"
    exp_text = experience or "an appropriate experience level"
    resume_text = (resume_highlights[:1000] + "...") if resume_highlights else "candidate background"
    jd_text = (jd[:1000] + "...") if jd else "job description"

    prompt = f"""
You are an expert interviewer. Produce ONE opening interview question (1-2 sentences, maximum)
tailored to the candidate and the role. Use the inputs below to decide tone and content.

Inputs:
- Role title: {role_text}
- Candidate experience: {exp_text}
- Resume highlights (summary): {resume_text}
- Job description: {jd_text}

Guidelines:
1. The question must be specific and role-aware — NOT "tell me about yourself".
2. For senior roles (e.g., '5-10 years', '10+'), prefer strategic / system-design / leadership openings.
3. For mid/junior roles, prefer practical project-based or technical-skills openings.
4. If the resume highlights show a strong technical project, ask a concise technical/hands-on opening.
5. If the resume shows leadership/impact or JD emphasizes collaboration, ask a behavioral opening
   that invites a STAR-style response (situation, task, action, result).
6. If JD mentions specific tools/stack (e.g., React, SQL, Azure), reference one relevant skill/tool.
7. Keep the question friendly, conversational, and 1-2 sentences only.
8. Do NOT include any prefatory text — only output the single question.

Choose the most useful opening for evaluating both fit and ability to provide a concrete example.
Return ONLY the question text (no JSON, no explanation).
"""

    # Call the LLM
    response = call_llm(prompt, temperature=0.7, max_tokens=160)

    if response and isinstance(response, str) and len(response.strip()) > 5:
        # Ensure it ends with punctuation
        q = response.strip()
        if not q.endswith(("?", ".")):
            q = q + "?"
        # Short-circuit long LLM outputs: truncate to 2 sentences if needed
        sentences = re.split(r'(?<=[.!?])\s+', q)
        if len(sentences) > 2:
            q = " ".join(sentences[:2]).strip()
        return q

    # Safe fallback
    return f"Can you walk me through one recent project that best demonstrates your fit for the {role_text} position and the key technical or leadership decisions you made?"


# ---------------------------------------------------------
# Question Generation - Follow-up (Chain of Thought)
# ---------------------------------------------------------
# ---------------------------------------------------------
# Universal Technical + Behavioral Follow-up Question Generator
# ---------------------------------------------------------
def generate_followup_question(history, role, jd, resume_highlights, max_questions, current_count):
    """Generate adaptive technical + behavioral questions for ANY role"""

    # Use only last 3 Q/A for context
    recent = history[-3:] if len(history) > 3 else history
    conversation = "\n".join([
        f"Q{i+1}: {item['question']}\nA{i+1}: {item['answer']}\nScore: {item['score']}/10"
        for i, item in enumerate(recent)
    ])

    prompt = f"""
You are an AI INTERVIEWER with expertise across ALL job roles.

Your job is to continue a professional interview by asking:
- Technical questions
- Behavioral questions
- Situational judgment questions
- Problem-solving questions
- Domain-specific knowledge questions
- Tools/framework knowledge checks
- System Design / Architecture scenarios (if relevant)

======================================================
ROLE CONTEXT
======================================================
Role Title: {role}
Job Description: {jd}
Resume Highlights: {resume_highlights}

======================================================
PREVIOUS CONVERSATION (last 3)
======================================================
{conversation}

======================================================
CORE RULES
======================================================
1. For TECHNICAL ROLES → include:
   - algorithms, OOP, DB, OS, networking, low-level design
   - frontend/backed specifics (React, Node, Java, Python, APIs)
   - cloud/DevOps (Docker, K8s, CI/CD)
   - ML/AI (if DS/ML role)

2. For ANALYST ROLES → include:
   - business questions, SQL, analytics, dashboards, KPIs

3. For PM ROLES → include:
   - product sense, prioritization, roadmaps, PRDs, metrics

4. For DESIGN ROLES → include:
   - UX principles, wireframes, accessibility, heuristics

5. For SALES/MARKETING → include:
   - funnels, KPIs, pitching, objection handling

======================================================
QUESTION STRATEGY
======================================================
- Alternate between behavioral and technical questions.
- If technical topics haven’t been tested yet → ask a technical question.
- If teamwork/communication not tested → ask behavioral.
- If role-specific tools not tested → ask tool/framework question.
- If depth missing → ask a deep-dive follow-up based on candidate’s previous answer.

======================================================
WHEN TO END
======================================================
End ONLY if:
- at least 5 questions have been asked AND
- all major competencies for the role are covered.

======================================================
OUTPUT FORMAT (STRICT JSON)
======================================================
{{
  "reasoning": "Why this question was chosen",
  "should_end": true/false,
  "question_type": "technical" | "behavioral" | "situational" | "design" | "tools" | "followup",
  "question": "The next interview question."
}}

Return ONLY JSON. No explanation outside JSON.
"""

    # Call LLM
    response = call_llm(prompt, temperature=0.6, max_tokens=600)
    data = parse_json_safe(response)

    if data:
        return {
            "should_end": data.get("should_end", False),
            "question": data.get("question", "")
        }

    # Fallback if parsing fails
    if current_count >= max_questions:
        return {"should_end": True, "question": ""}

    fallback = [
        "Can you explain a technical challenge you faced and how you solved it?",
        "Describe a time when you had to influence a team member.",
        "Tell me about a time you optimized a process.",
        "How do you handle conflicting priorities?",
        "Explain a concept from your field to a non-technical person."
    ]

    return {
        "should_end": False,
        "question": fallback[current_count % len(fallback)]
    }


# ---------------------------------------------------------
# Feedback Generation (Structured with Few-Shot)
# ---------------------------------------------------------
def generate_detailed_feedback(question, answer, role, jd, resume_highlights):
    """
    Generate detailed, multi-dimensional, role-aware feedback using strict evaluation criteria.
    Output is ALWAYS structured JSON.
    """

    prompt = f"""
You are a *senior technical + behavioral interview evaluator* with 20+ years of experience.
You grade answers with extreme precision for ANY role (Engineering, Data, PM, Design, Sales, HR, etc.).

===========================================================
🔍 EVALUATE THE CANDIDATE ANSWER ON THESE DIMENSIONS
===========================================================

1. **Relevance**
   - Did the candidate answer the ACTUAL question asked?
   - Did they stay on-topic or drift?

2. **Completeness**
   - Did they cover the core elements expected for this question?
   - Did they touch on the "why", "what", and "how"?

3. **Technical Depth (if role is technical)**
   - Are explanations accurate, logical, and technically correct?
   - Are examples real-world and tool/technology-specific?
   - Do they show understanding of system design, debugging, architecture, code quality, testing, etc.?

4. **Business/Product Depth (if role is non-technical or hybrid)**
   - Did the candidate talk about metrics, impact, reasoning, customer value, risks, tradeoffs?

5. **STAR Quality**  
   Evaluate implicitly:
   - **S**: Did they give enough context?
   - **T**: Was their responsibility clear?
   - **A**: Did they explain decisions, thought process, and reasoning?
   - **R**: Did they give measurable outcomes?

6. **Specificity**
   - Are examples concrete or vague?
   - Do they cite technologies, data, tools, metrics, stakeholders, timelines, constraints?

7. **Communication Quality**
   - Clarity, structure, coherence.
   - Do they ramble or stay structured?
   - Professional tone?

8. **Role Alignment**
   - Does the answer match expected competencies for the role: {role}?
   - Does it reference skills relevant to the job description: {jd} ?
   - Does it connect to resume strengths: {resume_highlights} ?

===========================================================
🎯 SCORING
===========================================================
Score MUST be between **1 and 10**:
- 1–3: Very weak, vague, incorrect, off-topic.
- 4–5: Below average, incomplete, lacks clarity or depth.
- 6–7: Average to good, correct but not strong enough, some detail missing.
- 8–9: Strong, structured, detailed, relevant, compelling.
- 10: Exceptional, interview-winning answer with measurable impact.

===========================================================
🧾 OUTPUT FORMAT (STRICT JSON ONLY)
===========================================================
Return ONLY valid JSON with fields:

{{
    "feedback": "A detailed 90–120 word paragraph covering relevance, depth, clarity, STAR quality, and role alignment.",
    "score": 1-10,
    "strengths": [
        "Clear strength 1 in one sentence.",
        "Clear strength 2 in one sentence."
    ],
    "improvements": [
        "Improvement 1 in one sentence.",
        "Improvement 2 in one sentence."
    ],
    "tags": [
        "technical-depth / communication / problem-solving / leadership / domain-knowledge / impact",
        "... up to 5 tags summarizing the answer"
    ]
}}

DO NOT include markdown, comments, reasoning logs, chain-of-thought, or any text outside JSON.
If the answer is empty or nonsense, return a JSON with:
- score = 1
- feedback explaining no usable content
- improvements focusing on answering properly
===========================================================

<candidate_answer>
QUESTION: {question}
ANSWER: {answer}
ROLE: {role}
</candidate_answer>

JSON Response:
"""

    response = call_llm(prompt, temperature=0.3, max_tokens=700)
    data = parse_json_safe(response)

    if data:
        # Validate & clamp score
        score = data.get("score", 5)
        try:
            score = int(score)
            score = max(1, min(10, score))
        except:
            score = 5

        return {
            "feedback": data.get("feedback", "Good response with room for improvement."),
            "score": score,
            "strengths": data.get("strengths", []),
            "improvements": data.get("improvements", []),
            "tags": data.get("tags", [])
        }

    # Fallback if JSON parsing fails
    return {
        "feedback": "Your answer was noted, but could not be evaluated due to formatting issues.",
        "score": 5,
        "strengths": ["Communicated basic ideas."],
        "improvements": ["Provide more structured, detailed examples.", "Use measurable outcomes or specifics."],
        "tags": ["fallback"]
    }


# ---------------------------------------------------------
# Final Report Generation (Comprehensive Analysis)
# ---------------------------------------------------------
def generate_final_report(history, role, experience, avg_score):
    """Generate comprehensive final report with actionable insights"""
    
    # Prepare performance summary
    performance_summary = "\n".join([
        f"Q{i+1} (Score: {item['score']}/10): {item['question'][:80]}..."
        for i, item in enumerate(history)
    ])
    
    prompt = f"""You are a senior career coach and interview expert providing comprehensive feedback.

<interview_summary>
Candidate Role: {role}
Experience Level: {experience}
Average Score: {avg_score:.1f}/10
Number of Questions: {len(history)}

Performance Breakdown:
{performance_summary}
</interview_summary>

<analysis_requirements>
Provide a comprehensive assessment covering:

1. OVERALL STRENGTHS (100-120 words)
   - What they did exceptionally well
   - Patterns of strong performance
   - Key differentiators

2. KEY AREAS FOR IMPROVEMENT (100-120 words)
   - Specific weaknesses identified
   - Patterns of struggle
   - Critical gaps for {role}

3. LEARNING RECOMMENDATIONS (120-150 words)
   - Specific skills/knowledge to develop
   - Resources (courses, books, certifications)
   - Practice strategies

4. ACTION PLAN (80-100 words)
   - 3-5 concrete next steps
   - Prioritized by impact
   - With timeframes
</analysis_requirements>

<tone>
- Professional but encouraging
- Specific and actionable
- Balanced (acknowledge strengths while addressing gaps)
- Forward-looking and motivating
</tone>

Return ONLY valid JSON:
{{
    "overall_strengths": "Detailed paragraph",
    "key_improvements": "Detailed paragraph",
    "learning_recommendations": "Detailed paragraph with specific resources",
    "action_plan": "Detailed paragraph with numbered steps"
}}

JSON Response:"""

    response = call_llm(prompt, temperature=0.6, max_tokens=2000)
    data = parse_json_safe(response)
    
    if data:
        return {
            "overall_strengths": data.get("overall_strengths", ""),
            "key_improvements": data.get("key_improvements", ""),
            "learning_recommendations": data.get("learning_recommendations", ""),
            "action_plan": data.get("action_plan", "")
        }
    
    # Enhanced fallback report based on actual performance
    performance_level = "excellent" if avg_score >= 8 else "good" if avg_score >= 6 else "developing"
    
    return {
        "overall_strengths": f"You demonstrated {performance_level} communication skills throughout the interview. Your responses showed genuine interest in the {role} position and effort to provide thoughtful answers. You maintained professionalism and engaged well with the questions asked.",
        
        "key_improvements": "Focus on providing more specific examples with quantifiable results. Practice the STAR method (Situation, Task, Action, Result) for behavioral questions. Work on articulating your achievements with concrete metrics and clear impact statements. Consider preparing 5-7 detailed stories from your experience that you can adapt to different questions.",
        
        "learning_recommendations": f"To excel in {role} interviews: 1) Study common {role} interview questions and prepare detailed STAR responses. 2) Practice articulating technical concepts and projects clearly. 3) Research companies thoroughly before interviews. 4) Consider mock interviews with peers or mentors. 5) Review {role} best practices and industry trends. Recommended resources: 'Cracking the PM Interview' book, LeetCode for technical roles, and industry-specific blogs.",
        
        "action_plan": "Week 1-2: Write out 5-7 STAR stories from your experience. Week 3-4: Practice answering common questions out loud, recording yourself. Month 2: Schedule 2-3 mock interviews with friends or use platforms like Pramp. Ongoing: Read industry blogs, join relevant communities, and stay updated on {role} trends. Set a goal to apply these improvements in your next interview."
    }


# ---------------------------------------------------------
# Helper: Test API Connection
# ---------------------------------------------------------
def test_groq_connection():
    """Test if Groq API is working"""
    try:
        response = call_llm("Say 'Connected'", temperature=0, max_tokens=10)
        return bool(response)
    except:
        return False

# ---------------------------------------------------------
# Get Available Models Info
# ---------------------------------------------------------
def get_model_info():
    """Return information about current models"""
    return {
        "primary": PRIMARY_MODEL,
        "fallback": FALLBACK_MODEL,
        "description": "Using Llama 3.3 70B (best quality) with 8B instant fallback"
    }