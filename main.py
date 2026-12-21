
import streamlit as st
import time
import os
import uuid
import html

from dotenv import load_dotenv

from utils.audio_processor import process_input
from core.transcriber import transcribe_all
from core.summarizer import summarize, generate_title
from core.extractor import (
    extract_action_items,
    extract_key_decisions,
    extract_questions
)
from core.rag_engine import build_rag_chain, ask_question


# --------------------------------------------------
# ENVIRONMENT
# --------------------------------------------------

load_dotenv()

GOOGLE_API_KEY = (
    os.getenv("GOOGLE_API_KEY")
    or st.secrets.get("GOOGLE_API_KEY", "")
)


# --------------------------------------------------
# PAGE CONFIG
# --------------------------------------------------

st.set_page_config(
    page_title="AI Video Assistant",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)


# --------------------------------------------------
# CUSTOM CSS
# --------------------------------------------------

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=JetBrains+Mono:wght@300;400;500&display=swap');

:root {
    --bg: #0a0a0f;
    --surface: #111118;
    --surface-2: #1a1a25;
    --border: #2a2a3a;
    --accent: #7c3aed;
    --accent-glow: #9f67ff;
    --accent-2: #06b6d4;
    --text: #e8e8f0;
    --text-muted: #7070a0;
    --success: #10b981;
    --warning: #f59e0b;
}

html, body, [class*="css"] {
    font-family: 'JetBrains Mono', monospace;
    background-color: var(--bg) !important;
    color: var(--text) !important;
}

.stApp {
    background: var(--bg) !important;
}

.stApp::before {
    content: '';
    position: fixed;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
    background-image:
        linear-gradient(rgba(124,58,237,0.03) 1px, transparent 1px),
        linear-gradient(90deg, rgba(124,58,237,0.03) 1px, transparent 1px);
    background-size: 40px 40px;
    pointer-events: none;
    z-index: 0;
}

[data-testid="stSidebar"] {
    background: var(--surface) !important;
    border-right: 1px solid var(--border) !important;
}

[data-testid="stSidebar"] * {
    color: var(--text) !important;
}

h1, h2, h3, h4, h5, h6 {
    font-family: 'Syne', sans-serif !important;
    color: var(--text) !important;
}

.hero-title {
    font-family: 'Syne', sans-serif;
    font-size: clamp(2rem, 5vw, 3.5rem);
    font-weight: 800;
    line-height: 1.1;
    margin: 0;
    background: linear-gradient(
        135deg,
        #ffffff 0%,
        var(--accent-glow) 50%,
        var(--accent-2) 100%
    );
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}

.hero-sub {
    font-size: 0.8rem;
    color: var(--text-muted);
    letter-spacing: 0.2em;
    text-transform: uppercase;
    margin-top: 0.5rem;
}

.card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 1.5rem;
    margin-bottom: 1rem;
    position: relative;
    overflow: hidden;
}

.card::before {
    content: '';
    position: absolute;
    top: 0;
    left: 0;
    width: 3px;
    height: 100%;
    background: linear-gradient(
        180deg,
        var(--accent),
        var(--accent-2)
    );
}

.card-title {
    font-family: 'Syne', sans-serif;
    font-size: 0.7rem;
    font-weight: 700;
    letter-spacing: 0.15em;
    text-transform: uppercase;
    color: var(--text-muted);
    margin-bottom: 0.75rem;
}

.card-content {
    font-size: 0.875rem;
    line-height: 1.7;
    color: var(--text);
    white-space: pre-wrap;
    overflow-wrap: anywhere;
}

.badge {
    display: inline-block;
    padding: 0.2rem 0.6rem;
    border-radius: 4px;
    font-size: 0.65rem;
    font-weight: 600;
    letter-spacing: 0.1em;
    text-transform: uppercase;
}

.badge-purple {
    background: rgba(124,58,237,0.2);
    color: var(--accent-glow);
    border: 1px solid rgba(124,58,237,0.3);
}

.badge-cyan {
    background: rgba(6,182,212,0.15);
    color: var(--accent-2);
    border: 1px solid rgba(6,182,212,0.3);
}

.badge-green {
    background: rgba(16,185,129,0.15);
    color: var(--success);
    border: 1px solid rgba(16,185,129,0.3);
}

.stTextInput input,
.stSelectbox > div > div,
.stFileUploader section {
    background: var(--surface-2) !important;
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
    color: var(--text) !important;
}

.stButton > button {
    background: linear-gradient(
        135deg,
        var(--accent),
        #5b21b6
    ) !important;
    color: white !important;
    border: none !important;
    border-radius: 8px !important;
    font-family: 'Syne', sans-serif !important;
    font-weight: 700 !important;
    padding: 0.6rem 1.5rem !important;
}

.stButton > button:hover {
    box-shadow: 0 8px 25px rgba(124,58,237,0.4) !important;
}

.status-bar {
    display: flex;
    align-items: center;
    gap: 0.75rem;
    padding: 0.75rem 1rem;
    background: var(--surface-2);
    border-radius: 8px;
    margin: 0.4rem 0;
    border: 1px solid var(--border);
    font-size: 0.8rem;
}

.status-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    flex-shrink: 0;
}

.dot-active {
    background: var(--accent-glow);
    box-shadow: 0 0 8px var(--accent-glow);
    animation: pulse 1.5s infinite;
}

.dot-done {
    background: var(--success);
}

.dot-pending {
    background: var(--border);
}

@keyframes pulse {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.4; }
}

.chat-container {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 1.25rem;
    max-height: 420px;
    overflow-y: auto;
    margin-bottom: 1rem;
}

.chat-msg {
    margin-bottom: 1rem;
    display: flex;
    flex-direction: column;
    gap: 0.2rem;
}

.chat-label {
    font-size: 0.65rem;
    font-weight: 700;
    letter-spacing: 0.15em;
    text-transform: uppercase;
}

.chat-bubble {
    display: inline-block;
    padding: 0.6rem 1rem;
    border-radius: 10px;
    font-size: 0.85rem;
    line-height: 1.6;
    max-width: 90%;
    overflow-wrap: anywhere;
}

.user-label {
    color: var(--accent-glow);
}

.bot-label {
    color: var(--accent-2);
}

.user-bubble {
    background: rgba(124,58,237,0.15);
    border: 1px solid rgba(124,58,237,0.25);
    align-self: flex-end;
}

.bot-bubble {
    background: rgba(6,182,212,0.1);
    border: 1px solid rgba(6,182,212,0.2);
    align-self: flex-start;
}

.transcript-box {
    background: var(--surface-2);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 1.25rem;
    font-size: 0.82rem;
    line-height: 1.8;
    max-height: 300px;
    overflow-y: auto;
    color: var(--text-muted);
    white-space: pre-wrap;
    word-break: break-word;
}

hr {
    border: none !important;
    border-top: 1px solid var(--border) !important;
    margin: 1.5rem 0 !important;
}

.stProgress > div > div > div {
    background: var(--accent) !important;
}

label {
    color: var(--text-muted) !important;
    font-size: 0.8rem !important;
}

::-webkit-scrollbar {
    width: 5px;
    height: 5px;
}

::-webkit-scrollbar-track {
    background: var(--bg);
}

::-webkit-scrollbar-thumb {
    background: var(--border);
    border-radius: 3px;
}
</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------

defaults = {
    "result": None,
    "chat_history": [],
    "processing": False,
    "pipeline_done": False,
    "pipeline_steps": {},
}

for key, default in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = default


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def step_status(steps: dict, key: str) -> str:
    status = steps.get(key, "pending")

    if status == "active":
        return "dot-active"

    if status == "done":
        return "dot-done"

    return "dot-pending"


def render_step_bar(label: str, key: str, icon: str):
    css = step_status(
        st.session_state.pipeline_steps,
        key
    )

    st.markdown(
        f"""
        <div class="status-bar">
            <div class="status-dot {css}"></div>
            <span>{icon} {label}</span>
        </div>
        """,
        unsafe_allow_html=True
    )


def save_uploaded_file(uploaded_file) -> str:
    upload_dir = os.path.join(
        "downloads",
        "uploads"
    )

    os.makedirs(upload_dir, exist_ok=True)

    extension = os.path.splitext(
        uploaded_file.name
    )[1].lower()

    unique_filename = (
        f"{uuid.uuid4().hex}{extension}"
    )

    file_path = os.path.join(
        upload_dir,
        unique_filename
    )

    with open(file_path, "wb") as f:
        f.write(uploaded_file.getbuffer())

    return file_path


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

with st.sidebar:

    st.markdown(
        '<div class="hero-title" style="font-size:1.6rem">'
        '🎬 AI<br>Video</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="hero-sub">Meeting Intelligence</div>',
        unsafe_allow_html=True
    )

    st.markdown("---")

    st.markdown(
        '<span class="badge badge-purple">Input</span>',
        unsafe_allow_html=True
    )

    input_type = st.radio(
        "Choose input type",
        [
            "YouTube URL",
            "Upload Audio / Video"
        ],
        index=0
    )

    source = ""
    uploaded_file = None

    if input_type == "YouTube URL":

        source = st.text_input(
            "YouTube URL",
            placeholder="https://youtube.com/watch?v=..."
        )

    else:

        uploaded_file = st.file_uploader(
            "Upload Audio / Video",
            type=[
                "mp3",
                "wav",
                "m4a",
                "aac",
                "mp4",
                "mov",
                "mkv",
                "webm"
            ],
            help="Upload an audio or video file."
        )

    language = st.selectbox(
        "Language",
        ["english", "hinglish"],
        index=0
    )

    run_btn = st.button(
        "⚡ Analyse",
        use_container_width=True
    )

    if st.session_state.pipeline_done:

        st.markdown("---")

        st.markdown(
            '<span class="badge badge-green">'
            'Pipeline Status</span>',
            unsafe_allow_html=True
        )

        for step, icon, label in [
            ("audio", "🔊", "Audio Processing"),
            ("transcript", "📝", "Transcription"),
            ("title", "🏷️", "Title Generation"),
            ("summary", "📋", "Summarisation"),
            ("extract", "🔍", "Extraction"),
            ("rag", "🧠", "RAG Engine"),
        ]:
            render_step_bar(label, step, icon)


# --------------------------------------------------
# MAIN HEADER
# --------------------------------------------------

st.markdown(
    '<div class="hero-title">AI Video Assistant</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="hero-sub">'
    'Transcribe · Summarise · Chat with your meetings'
    '</div>',
    unsafe_allow_html=True
)

st.markdown("---")


# --------------------------------------------------
# RUN PIPELINE
# --------------------------------------------------

if run_btn:

    # Validate input
    if input_type == "YouTube URL" and not source.strip():

        st.error("Please enter a YouTube URL.")

    elif (
        input_type == "Upload Audio / Video"
        and uploaded_file is None
    ):

        st.error("Please upload an audio or video file.")

    else:

        # Prepare source
        if input_type == "YouTube URL":

            input_source = source.strip()

        else:

            input_source = save_uploaded_file(
                uploaded_file
            )

        # Reset previous results
        st.session_state.pipeline_done = False
        st.session_state.result = None
        st.session_state.chat_history = []
        st.session_state.pipeline_steps = {}

        progress_placeholder = st.empty()

        def update_step(key, state):
            st.session_state.pipeline_steps[key] = state

        try:

            with progress_placeholder.container():
                st.info(
                    "⚙️ Pipeline running — "
                    "please wait while your content is processed."
                )

            # STEP 1: AUDIO PROCESSING
            update_step("audio", "active")

            chunks = process_input(input_source)

            update_step("audio", "done")

            # STEP 2: TRANSCRIPTION
            update_step("transcript", "active")

            transcript = transcribe_all(
                chunks,
                language
            )

            if not transcript or not str(transcript).strip():
                raise RuntimeError(
                    "Transcription returned empty output."
                )

            update_step("transcript", "done")

            # STEP 3: TITLE GENERATION
            update_step("title", "active")

            title = generate_title(transcript)

            update_step("title", "done")

            # STEP 4: SUMMARIZATION
            update_step("summary", "active")

            summary = summarize(transcript)

            update_step("summary", "done")

            # STEP 5: EXTRACTION
            update_step("extract", "active")

            action_items = extract_action_items(
                transcript
            )

            decisions = extract_key_decisions(
                transcript
            )

            questions = extract_questions(
                transcript
            )

            update_step("extract", "done")

            # STEP 6: RAG ENGINE
            update_step("rag", "active")

            rag_chain = build_rag_chain(
                transcript
            )

            update_step("rag", "done")

            # SAVE RESULTS
            st.session_state.result = {
                "title": title,
                "transcript": transcript,
                "summary": summary,
                "action_items": action_items,
                "key_decisions": decisions,
                "open_questions": questions,
                "rag_chain": rag_chain,
            }

            st.session_state.pipeline_done = True

            progress_placeholder.success(
                "✅ Analysis complete!"
            )

            time.sleep(0.5)

            st.rerun()

        except Exception as e:

            for key in [
                "audio",
                "transcript",
                "title",
                "summary",
                "extract",
                "rag"
            ]:

                if (
                    st.session_state.pipeline_steps.get(key)
                    == "active"
                ):
                    st.session_state.pipeline_steps[key] = "pending"

            progress_placeholder.error(
                f"❌ Error: {e}"
            )


# --------------------------------------------------
# DISPLAY RESULTS
# --------------------------------------------------

if st.session_state.result:

    r = st.session_state.result

    # TITLE
    safe_title = html.escape(
        str(r["title"])
    )

    st.markdown(
        f"""
        <div class="card">
            <div class="card-title">
                📌 Session Title
            </div>
            <div style="
                font-family:'Syne',sans-serif;
                font-size:1.4rem;
                font-weight:700;
                color:var(--text)
            ">
                {safe_title}
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    # SUMMARY AND TRANSCRIPT
    col1, col2 = st.columns(
        [3, 2],
        gap="medium"
    )

    with col1:

        st.markdown(
            '<div class="card">'
            '<div class="card-title">📋 Summary</div>',
            unsafe_allow_html=True
        )

        st.markdown(r["summary"])

        st.markdown("</div>", unsafe_allow_html=True)

    with col2:

        with st.expander(
            "📝 Full Transcript",
            expanded=False
        ):

            st.text(r["transcript"])

    # ACTION ITEMS, DECISIONS, QUESTIONS
    c1, c2, c3 = st.columns(
        3,
        gap="medium"
    )

    with c1:

        st.markdown(
            '<div class="card">'
            '<div class="card-title">✅ Action Items</div>',
            unsafe_allow_html=True
        )

        st.markdown(r["action_items"])

        st.markdown("</div>", unsafe_allow_html=True)

    with c2:

        st.markdown(
            '<div class="card">'
            '<div class="card-title">🔑 Key Decisions</div>',
            unsafe_allow_html=True
        )

        st.markdown(r["key_decisions"])

        st.markdown("</div>", unsafe_allow_html=True)

    with c3:

        st.markdown(
            '<div class="card">'
            '<div class="card-title">❓ Open Questions</div>',
            unsafe_allow_html=True
        )

        st.markdown(r["open_questions"])

        st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("---")

    # --------------------------------------------------
    # RAG CHAT
    # --------------------------------------------------

    st.markdown(
        """
        <div style="
            font-family:'Syne',sans-serif;
            font-size:1.2rem;
            font-weight:700;
            margin-bottom:1rem
        ">
            💬 Chat with your Meeting
        </div>
        """,
        unsafe_allow_html=True
    )

    # CHAT HISTORY
    if st.session_state.chat_history:

        chat_html = '<div class="chat-container">'

        for msg in st.session_state.chat_history:

            safe_content = html.escape(
                str(msg["content"])
            )

            if msg["role"] == "user":

                chat_html += f"""
                <div class="chat-msg"
                     style="align-items:flex-end">
                    <span class="chat-label user-label">
                        You
                    </span>
                    <div class="chat-bubble user-bubble">
                        {safe_content}
                    </div>
                </div>
                """

            else:

                chat_html += f"""
                <div class="chat-msg"
                     style="align-items:flex-start">
                    <span class="chat-label bot-label">
                        🤖 Assistant
                    </span>
                    <div class="chat-bubble bot-bubble">
                        {safe_content}
                    </div>
                </div>
                """

        chat_html += "</div>"

        st.markdown(
            chat_html,
            unsafe_allow_html=True
        )

    else:

        st.markdown(
            """
            <div class="card" style="
                text-align:center;
                padding:2rem
            ">
                <div style="
                    font-size:2rem;
                    margin-bottom:0.5rem
                ">
                    💬
                </div>
                <div style="
                    color:var(--text-muted);
                    font-size:0.85rem
                ">
                    Ask anything about your meeting transcript.
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

    # CHAT INPUT
    with st.form("chat_form", clear_on_submit=True):

        user_input = st.text_input(
            "Your question",
            placeholder="What were the main decisions made?"
        )

        send_btn = st.form_submit_button(
            "Send →",
            use_container_width=True
        )

    if send_btn and user_input.strip():

        with st.spinner("Thinking..."):

            try:

                answer = ask_question(
                    r["rag_chain"],
                    user_input.strip()
                )

                st.session_state.chat_history.append(
                    {
                        "role": "user",
                        "content": user_input.strip()
                    }
                )

                st.session_state.chat_history.append(
                    {
                        "role": "assistant",
                        "content": answer
                    }
                )

                st.rerun()

            except Exception as e:

                st.error(
                    f"Chat error: {e}"
                )

    # CLEAR CHAT
    if st.session_state.chat_history:

        if st.button(
            "🗑️ Clear Chat",
            type="secondary"
        ):

            st.session_state.chat_history = []

            st.rerun()


# --------------------------------------------------
# EMPTY STATE
# --------------------------------------------------

else:

    st.markdown(
        """
        <div style="
            display:flex;
            flex-direction:column;
            align-items:center;
            justify-content:center;
            padding:5rem 2rem;
            text-align:center
        ">

            <div style="
                font-size:4rem;
                margin-bottom:1rem
            ">
                🎬
            </div>

            <div style="
                font-family:'Syne',sans-serif;
                font-size:1.5rem;
                font-weight:700;
                color:var(--text);
                margin-bottom:0.5rem
            ">
                Ready to Analyse
            </div>

            <div style="
                color:var(--text-muted);
                font-size:0.85rem;
                max-width:420px;
                line-height:1.7
            ">
                Enter a YouTube URL or upload an audio/video
                file in the sidebar. Choose your language and
                click Analyse to get started.
            </div>

            <div style="
                margin-top:2rem;
                display:flex;
                gap:1rem;
                flex-wrap:wrap;
                justify-content:center
            ">
                <span class="badge badge-purple">
                    Transcription
                </span>

                <span class="badge badge-cyan">
                    Summarisation
                </span>

                <span class="badge badge-green">
                    RAG Chat
                </span>
            </div>

        </div>
        """,
        unsafe_allow_html=True
    )
