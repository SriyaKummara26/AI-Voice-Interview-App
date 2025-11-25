# app.py
import streamlit as st
import base64
import os
import time
from datetime import datetime
from dotenv import load_dotenv

# Load env first
load_dotenv()

# check GROQ key early (gives clear message to user)
if not os.getenv("GROQ_API_KEY"):
    st.error("❌ GROQ_API_KEY not found! Please create a .env file with your API key.")
    st.info("Get your FREE API key from: https://console.groq.com")
    st.stop()

# Core imports
import streamlit.components.v1 as components

from utils.tts import speak_question_async
from utils.stt import transcribe_audio_groq, detect_silence_duration, analyze_voice_command
from utils.llm import (
    generate_opening_question,
    generate_followup_question,
    generate_detailed_feedback,
    parse_resume,
    generate_final_report
)

# Page config
st.set_page_config(
    page_title="AI Voice Interview Assistant",
    layout="wide",
    initial_sidebar_state="collapsed",
    page_icon="🤖"
)

# ---------------------------
# Configuration (avatar file)
# ---------------------------
# Developer-provided uploaded image path (use this path exactly)
DEFAULT_AVATAR_PATH = "/mnt/data/A_digital_illustration_features_a_close-up_portrai.png"

# ---------------------------
# Helper: load CSS
# ---------------------------
def inject_css():
    st.markdown(
        """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;500;600;700&display=swap');
    * { font-family: 'Poppins', sans-serif; }
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}

    .stApp { background: linear-gradient(135deg, #f5f7ff 0%, #eef2ff 100%); }

    .card {
        background: rgba(255,255,255,0.98);
        border-radius: 18px;
        padding: 24px;
        box-shadow: 0 8px 30px rgba(20,20,50,0.06);
    }

    .title {
        font-size: 30px;
        font-weight: 700;
        margin-bottom: 0;
        color: #1f2937;
    }

    .subtitle {
        color: #4b5563;
        margin-top: 6px;
        margin-bottom: 16px;
    }

    /* avatar small circular image - option B */
    .avatar-small {
        width: 96px;
        height: 96px;
        border-radius: 50%;
        overflow: hidden;
        border: 4px solid white;
        box-shadow: 0 8px 30px rgba(99,102,241,0.15);
        transition: transform 0.25s ease, box-shadow 0.25s ease;
        display:inline-block;
    }

    .avatar-small img { width: 100%; height: 100%; object-fit: cover; display:block; }

    /* speaking pulse effect */
    .avatar-small.speaking {
        transform: scale(1.06);
        box-shadow: 0 10px 40px rgba(99,102,241,0.28);
        animation: pulse 1.2s infinite;
    }

    @keyframes pulse {
        0% { box-shadow: 0 6px 30px rgba(99,102,241,0.18); transform: scale(1.00); }
        50% { box-shadow: 0 18px 50px rgba(99,102,241,0.28); transform: scale(1.06); }
        100% { box-shadow: 0 6px 30px rgba(99,102,241,0.18); transform: scale(1.00); }
    }

    .question-bubble {
        background: linear-gradient(90deg,#6366f1,#7c3aed);
        color: white;
        padding: 18px 22px;
        border-radius: 14px;
        font-size: 1.05rem;
        box-shadow: 0 8px 30px rgba(99,102,241,0.12);
        max-width: 900px;
    }

    .recording-badge {
        display:inline-flex;
        align-items:center;
        gap:10px;
        padding:10px 16px;
        border-radius:999px;
        font-weight:600;
    }
    .listening { background: linear-gradient(90deg,#06b6d4,#06b6d4); color:white; }
    .processing { background: linear-gradient(90deg,#10b981,#06b6d4); color:white; }

    .transcript-box {
        background: #f8fafc;
        border-left: 4px solid #6366f1;
        padding: 14px;
        border-radius: 10px;
        color: #111827;
    }

    .feedback-card {
        background: linear-gradient(90deg,#fff7ed,#fff1f2);
        border-left: 5px solid #fb7185;
        padding: 14px;
        border-radius: 10px;
    }

    .stButton > button { border-radius: 999px; padding: 10px 18px; }
    </style>
    """,
        unsafe_allow_html=True,
    )


inject_css()

# ---------------------------
# Helper: load avatar image as base64
# ---------------------------
def get_avatar_b64(path=DEFAULT_AVATAR_PATH):
    if os.path.exists(path):
        try:
            with open(path, "rb") as f:
                return base64.b64encode(f.read()).decode()
        except Exception:
            return None
    return None

AVATAR_B64 = get_avatar_b64(DEFAULT_AVATAR_PATH)

# ---------------------------
# Session state init
# ---------------------------
def init_state():
    defaults = {
        "stage": "setup",   # setup, interview, report
        "name": "",
        "role": "",
        "experience": "",
        "jd": "",
        "resume_highlights": "",
        "current_question": "",
        "question_count": 0,
        "max_questions": 7,
        "history": [],
        "is_speaking": False,
        "total_score": 0,
        "interview_start_time": None,
        "awaiting_confirmation": False,
        "silence_count": 0,
        "last_transcript": "",
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

init_state()

# ---------------------------
# Render SETUP stage
# ---------------------------
def render_setup():
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('', unsafe_allow_html=True)

    # avatar + title
    avatar_html = ""
    if AVATAR_B64:
        avatar_html = f'<div class="avatar-small"><img src="data:image/png;base64,{AVATAR_B64}"/></div>'
    else:
        avatar_html = '<div class="avatar-small"><div style="display:flex;align-items:center;justify-content:center;height:100%;font-size:40px">🤖</div></div>'

    st.markdown(f'{avatar_html}<div><div class="title">AI Voice Interview Assistant</div><div class="subtitle">Practice with voice mock interviews & get quick feedback</div></div>', unsafe_allow_html=True)
    st.markdown('')

    col1, col2 = st.columns(2)
    with col1:
        name = st.text_input("Your name", value=st.session_state.name, placeholder="e.g., Shriya K")
        role = st.text_input("Role you're preparing for", value=st.session_state.role, placeholder="e.g., Data Analyst (leave blank for default)")
        experience = st.selectbox("Years of experience", ["0-1 (Entry)", "1-3 (Junior)", "3-5 (Mid)", "5-10 (Senior)", "10+ (Lead)"])

    with col2:
        max_q = st.slider("Number of questions", min_value=3, max_value=15, value=7)
        resume_file = st.file_uploader("Upload resume (optional)", type=["pdf", "txt"])
        jd = st.text_area("Job description (optional)", height=140, placeholder="Paste the JD to make questions more role-specific")

    st.markdown("---")
    if st.button("Start Interview", use_container_width=True):
        if not name.strip():
            st.error("Please enter your name to begin.")
            return
        st.session_state.name = name.strip()
        st.session_state.role = role.strip() or "Software Engineer"
        st.session_state.experience = experience
        st.session_state.max_questions = max_q
        st.session_state.jd = jd.strip()
        st.session_state.interview_start_time = datetime.now()

        # parse resume if provided
        if resume_file:
            raw = resume_file.read()
            try:
                text = raw.decode("utf-8")
            except:
                text = raw.decode("latin-1", errors="ignore")
            parsed_name, highlights = parse_resume(text)
            if parsed_name and parsed_name != "Candidate":
                st.session_state.name = parsed_name
            st.session_state.resume_highlights = highlights

        # generate opening question
        opening = generate_opening_question(
            st.session_state.role,
            st.session_state.experience,
            st.session_state.resume_highlights,
            st.session_state.jd
        )
        st.session_state.current_question = opening
        st.session_state.question_count = 1
        st.session_state.stage = "interview"
        st.session_state.total_score = 0
        st.session_state.history = []
        st.rerun()

    st.markdown('</div>', unsafe_allow_html=True)

# ---------------------------
# Render INTERVIEW stage
# ---------------------------
def render_interview():
    st.markdown('<div class="card">', unsafe_allow_html=True)

    # header: name + progress + reset
    c1, c2, c3 = st.columns([2, 3, 1])
    with c1:
        st.markdown(f"**👤 {st.session_state.name}**")
    with c2:
        pct = int((st.session_state.question_count / st.session_state.max_questions) * 100)
        st.markdown(f'<div style="padding-top:6px"><strong>Question {st.session_state.question_count} of {st.session_state.max_questions}</strong></div>', unsafe_allow_html=True)
        st.progress(st.session_state.question_count / st.session_state.max_questions)
    with c3:
        if st.button("🔄 Reset Interview"):
            for k in list(st.session_state.keys()):
                del st.session_state[k]
            st.rerun = getattr(st, "rerun", None)
            # safe rerun:
            st.rerun() if callable(getattr(st, "rerun", None)) else st.rerun()

    st.markdown("---")

    # avatar (small) & question bubble
    avatar_html = ''
    if AVATAR_B64:
        avatar_html = f'<div class="avatar-small {"speaking" if st.session_state.is_speaking else ""}"><img src="data:image/png;base64,{AVATAR_B64}"/></div>'
    else:
        # fallback emoji avatar
        avatar_html = f'<div class="avatar-small {"speaking" if st.session_state.is_speaking else ""}"><div style="display:flex;align-items:center;justify-content:center;height:100%;font-size:40px">🤖</div></div>'

    st.markdown(f'<div style="display:flex;align-items:center;gap:16px">{avatar_html}<div class="question-bubble">{st.session_state.current_question}</div></div>', unsafe_allow_html=True)

    # TTS: play question and toggle speaking state
    if not st.session_state.is_speaking:
        st.session_state.is_speaking = True
        try:
            audio = speak_question_async(st.session_state.current_question)
            st.audio(audio, format="audio/mp3", autoplay=True)
        except Exception as e:
            st.warning("TTS failed to play question (check edge-tts). Proceeding without audio.")
        # small pause to allow audio to start; keep is_speaking True briefly to animate avatar
        time.sleep(0.8)
        st.session_state.is_speaking = False

    st.markdown("")

    # Listening badge
    if not st.session_state.awaiting_confirmation:
        st.markdown('<div class="recording-badge listening">🎤 Listening... speak your answer</div>', unsafe_allow_html=True)
        audio_blob = st.audio_input("", key=f"audio_{st.session_state.question_count}")

        if audio_blob:
            # show processing
            st.markdown('<div class="recording-badge processing">⏳ Processing your answer...</div>', unsafe_allow_html=True)

            # save
            audio_path = f"audio/answer_{st.session_state.question_count}.wav"
            with open(audio_path, "wb") as f:
                f.write(audio_blob.read())

            # quick silence detection (optional)
            try:
                has_speech = detect_silence_duration(audio_path)
            except Exception:
                has_speech = True

            if not has_speech:
                st.session_state.silence_count += 1
                if st.session_state.silence_count >= 2:
                    st.warning("⚠️ It seems there was no speech detected. Are you still there?")
                    st.session_state.awaiting_confirmation = True
                    st.rerun()
                else:
                    st.info("🔁 No speech detected. I'll repeat the question.")
                    time.sleep(1.2)
                    st.rerun()
            else:
                # transcribe
                transcript = transcribe_audio_groq(audio_path)
                st.session_state.last_transcript = transcript or ""
                # analyze for voice commands
                cmd = analyze_voice_command(transcript or "")

                if cmd == "repeat":
                    # repeat current question by re-running (TTS will play again)
                    st.info("Repeating the question...")
                    st.rerun()
                elif cmd == "skip":
                    # create next question based on blank answer
                    next_q = generate_followup_question(
                        st.session_state.history,
                        st.session_state.role,
                        st.session_state.jd,
                        st.session_state.resume_highlights,
                        st.session_state.max_questions,
                        st.session_state.question_count
                    )
                    if next_q.get("should_end"):
                        st.session_state.stage = "report"
                        st.rerun()
                    else:
                        st.session_state.current_question = next_q.get("question", "Let's move on.")
                        st.session_state.question_count += 1
                        st.rerun()
                elif cmd == "stop":
                    st.success("Interview ended by voice command.")
                    st.session_state.stage = "report"
                    st.rerun()
                else:
                    # Normal flow: produce feedback + next question
                    if not transcript:
                        st.warning("Couldn't transcribe audio reliably. Try again or type your answer.")
                        st.rerun()

                    # show transcript
                    st.markdown(f'<div class="transcript-box"><strong>Your Answer:</strong><div style="margin-top:8px">{st.session_state.last_transcript}</div></div>', unsafe_allow_html=True)

                    # generate feedback
                    try:
                        feedback_data = generate_detailed_feedback(
                            st.session_state.current_question,
                            st.session_state.last_transcript,
                            st.session_state.role,
                            st.session_state.jd,
                            st.session_state.resume_highlights
                        )
                    except Exception as e:
                        st.warning("Feedback generation failed; using fallback.")
                        feedback_data = {
                            "feedback": "Could not generate feedback.",
                            "score": 6,
                            "strengths": "Clear communication.",
                            "improvements": "Add more specifics."
                        }

                    # store
                    st.session_state.history.append({
                        "question": st.session_state.current_question,
                        "answer": st.session_state.last_transcript,
                        "feedback": feedback_data.get("feedback", ""),
                        "score": int(feedback_data.get("score", 6)),
                        "strengths": feedback_data.get("strengths", ""),
                        "improvements": feedback_data.get("improvements", "")
                    })
                    st.session_state.total_score += int(feedback_data.get("score", 6))

                    # show quick feedback
                    st.markdown(
                        f'<div class="feedback-card"><strong>💡 Quick Feedback</strong><p style="margin-top:8px">{feedback_data.get("feedback","")}</p><div style="margin-top:8px" class="score-display">Score: {feedback_data.get("score", 6)}/10</div></div>',
                        unsafe_allow_html=True
                    )

                    # decide next
                    if st.session_state.question_count >= st.session_state.max_questions:
                        st.success("🎉 Reached the configured question limit.")
                        st.session_state.stage = "report"
                        st.rerun()
                    else:
                        # ask LLM for followup and whether to end
                        try:
                            next_q = generate_followup_question(
                                st.session_state.history,
                                st.session_state.role,
                                st.session_state.jd,
                                st.session_state.resume_highlights,
                                st.session_state.max_questions,
                                st.session_state.question_count
                            )
                        except Exception:
                            next_q = {"should_end": False, "question": "Can you describe a challenging project you worked on and how you approached it?"}

                        if next_q.get("should_end"):
                            st.success("🎉 All topics covered — preparing final report.")
                            st.session_state.stage = "report"
                            st.rerun()
                        else:
                            st.session_state.current_question = next_q.get("question", "Tell me more about that.")
                            st.session_state.question_count += 1
                            # small delay to let UI update and play next TTS
                            time.sleep(1.0)
                            st.rerun()

    else:
        # awaiting confirmation UI
        st.warning("⚠️ Are you still there? Please confirm.")
        c1, c2 = st.columns(2)
        with c1:
            if st.button("✅ Yes, Continue"):
                st.session_state.awaiting_confirmation = False
                st.session_state.silence_count = 0
                st.rerun()
        with c2:
            if st.button("❌ End Interview"):
                st.session_state.stage = "report"
                st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)

# ---------------------------
# Render REPORT stage
# ---------------------------
def render_report():
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown(f"<h2>📊 Interview Report — {st.session_state.name}</h2>", unsafe_allow_html=True)
    avg = st.session_state.total_score / len(st.session_state.history) if st.session_state.history else 0.0
    duration_min = (datetime.now() - st.session_state.interview_start_time).seconds // 60 if st.session_state.interview_start_time else 0
    performance = "Excellent" if avg >= 8 else "Good" if avg >= 6 else "Needs Work"

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Questions", len(st.session_state.history))
    with col2:
        st.metric("Avg Score", f"{avg:.1f}/10")
    with col3:
        st.metric("Duration", f"{duration_min} min")
    with col4:
        st.metric("Performance", performance)

    st.markdown("---")
    st.subheader("Question-by-question")
    for i, item in enumerate(st.session_state.history, 1):
        with st.expander(f"Q{i}: {item['question']} — Score: {item['score']}/10"):
            st.markdown(f"**Answer:** {item['answer']}")
            st.markdown(f"**Strengths:** {item.get('strengths','')}")
            st.markdown(f"**Improvements:** {item.get('improvements','')}")
            st.markdown(f"**Feedback:** {item.get('feedback','')}")

    st.markdown("---")
    with st.spinner("Generating comprehensive final report..."):
        try:
            final = generate_final_report(
                st.session_state.history,
                st.session_state.role,
                st.session_state.experience,
                avg
            )
        except Exception:
            final = {
                "overall_strengths": "N/A",
                "key_improvements": "N/A",
                "learning_recommendations": "N/A",
                "action_plan": "N/A"
            }

    st.subheader("Overall assessment")
    st.markdown(f"**Strengths:** {final.get('overall_strengths','')}")
    st.markdown(f"**Key improvements:** {final.get('key_improvements','')}")
    st.markdown(f"**Learning recommendations:** {final.get('learning_recommendations','')}")
    st.markdown(f"**Action plan:** {final.get('action_plan','')}")
    st.markdown("<br>")

    # Controls
    c1, c2 = st.columns(2)
    with c1:
        if st.button("📄 Download Report (soon)", use_container_width=True):
            st.info("PDF export will be available soon.")
    with c2:
        if st.button("🔄 Start New Interview", use_container_width=True):
            for k in list(st.session_state.keys()):
                del st.session_state[k]
            st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)

# ---------------------------
# Main Router
# ---------------------------
# Global reset always available
if st.sidebar.button("Reset Interview"):
    for k in list(st.session_state.keys()):
        del st.session_state[k]
    st.rerun()

if st.session_state.stage == "setup":
    render_setup()
elif st.session_state.stage == "interview":
    render_interview()
elif st.session_state.stage == "report":
    render_report()
else:
    # fallback to setup
    st.session_state.stage = "setup"
    st.rerun()
