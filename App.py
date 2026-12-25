import os
import hashlib
from html import escape

import chromadb
import streamlit as st
from groq import Groq
from pypdf import PdfReader


st.set_page_config(
    page_title="Chat with your PDF | RAG",
    page_icon="📄",
    layout="centered",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');

    :root {
        color-scheme: light;
        --ink: #17221d;
        --muted: #727d76;
        --green: #286447;
        --green-dark: #1e5038;
        --green-soft: #e9f2eb;
        --line: #e5e9e4;
        --paper: #fffefa;
        --shadow-sm: 0 2px 8px rgba(29, 49, 37, .045);
        --shadow-lg: 0 24px 70px rgba(29, 49, 37, .09);
    }
    *, *::before, *::after { box-sizing: border-box; }
    html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
    .stApp {
        color: var(--ink);
        background-color: #f5f6f2;
        background-image:
            radial-gradient(ellipse at 50% -18%, rgba(177, 205, 181, .42), transparent 46%),
            radial-gradient(ellipse at 100% 35%, rgba(226, 218, 194, .22), transparent 38%),
            linear-gradient(180deg, #f7f8f4 0%, #f8f8f5 52%, #f1f3ee 100%);
        background-attachment: fixed;
    }
    [data-testid="stHeader"] { background: transparent; }
    [data-testid="stToolbar"] { right: 1rem; }
    .block-container { max-width: 920px; padding: 4.5rem 1.5rem 8rem; }

    .hero { text-align: center; margin: 0 auto 2.7rem; max-width: 730px; animation: rise-in .7s ease-out both; }
    .eyebrow {
        display: inline-flex; align-items: center; gap: .55rem;
        border: 1px solid rgba(62, 113, 76, .18); border-radius: 99px;
        padding: .48rem .92rem; color: #315f40;
        background: linear-gradient(135deg, rgba(239, 247, 239, .96), rgba(226, 239, 226, .78));
        box-shadow: inset 0 1px 0 rgba(255,255,255,.8), 0 3px 12px rgba(42, 92, 55, .055);
        font-size: .76rem; font-weight: 700; letter-spacing: .075em; text-transform: uppercase;
    }
    .hero h1 {
        color: #14241b; font: 800 clamp(2.7rem, 7vw, 4rem)/1.04 'Manrope', sans-serif;
        letter-spacing: -.065em; margin: 1.35rem 0 .85rem;
        text-wrap: balance;
    }
    .hero p { color: #68746c; font-size: 1.075rem; line-height: 1.75; margin: 0 auto; max-width: 610px; text-wrap: pretty; }
    .section-label { color: #26352c; font-weight: 700; font-size: .91rem; letter-spacing: -.01em; margin: 0 0 .65rem; }

    [data-testid="stFileUploader"] {
        position: relative; overflow: hidden; isolation: isolate;
        background: linear-gradient(135deg, rgba(255,255,255,.94), rgba(250,252,249,.9));
        border: 1px solid rgba(91, 133, 99, .25); border-radius: 20px;
        padding: .9rem 1.05rem; box-shadow: var(--shadow-sm), inset 0 1px 0 #fff;
        transition: border-color .2s ease, box-shadow .2s ease, transform .2s ease;
    }
    [data-testid="stFileUploader"]:hover {
        border-color: rgba(48, 111, 68, .48); box-shadow: 0 12px 34px rgba(40, 83, 51, .09), inset 0 1px 0 #fff;
        transform: translateY(-1px);
    }
    [data-testid="stFileUploader"] section { border: 0; padding: .25rem; }
    [data-testid="stFileUploader"] small { color: #849087; }
    [data-testid="stFileUploader"] button {
        border: 1px solid #dbe4dc; border-radius: 10px; color: #263a2e;
        background: linear-gradient(180deg, #fff, #f8faf7); font-weight: 700;
        box-shadow: 0 1px 2px rgba(22, 40, 28, .06); transition: all .18s ease;
    }
    [data-testid="stFileUploader"] button:hover { border-color: #9fb9a4; color: var(--green-dark); background: #f4f8f3; }

    .info-card {
        margin: 1.1rem 0 1.7rem; padding: 1.15rem 1.35rem; border: 1px solid rgba(224, 229, 221, .9);
        border-radius: 16px; background: rgba(255,255,255,.62); color: #727c74;
        text-align: center; line-height: 1.65; font-size: .94rem;
        box-shadow: inset 0 1px 0 rgba(255,255,255,.9);
    }
    .file-card {
        display: flex; align-items: center; gap: 1rem; padding: 1.05rem 1.2rem;
        margin: .95rem 0 1.25rem; background: linear-gradient(110deg, #eef5ee, #f5f8f2);
        border: 1px solid #dce8dc; border-radius: 16px; color: #315a3f;
        box-shadow: var(--shadow-sm); animation: rise-in .35s ease-out both;
    }
    .file-icon { display: grid; place-items: center; width: 42px; height: 46px; border-radius: 11px; background: #fff; box-shadow: 0 2px 8px rgba(33, 77, 45, .08); font-size: 1.3rem; }
    .file-name { font-weight: 700; color: #244c34; overflow-wrap: anywhere; }
    .file-meta { color: #78877b; font-size: .8rem; margin-top: .2rem; }

    [data-testid="stMetric"] {
        min-height: 104px; background: linear-gradient(145deg, rgba(255,255,255,.92), rgba(250,251,247,.78));
        border: 1px solid rgba(226, 231, 224, .95); border-radius: 16px; padding: .95rem 1.05rem;
        box-shadow: var(--shadow-sm), inset 0 1px 0 rgba(255,255,255,.95);
        transition: transform .18s ease, box-shadow .18s ease;
    }
    [data-testid="stMetric"]:hover { transform: translateY(-2px); box-shadow: 0 12px 25px rgba(33, 56, 40, .07); }
    [data-testid="stMetricLabel"] { color: #78837a; font-size: .79rem; font-weight: 600; }
    [data-testid="stMetricValue"] { color: #244d36; font: 700 1.65rem 'Manrope', sans-serif; letter-spacing: -.04em; }

    [data-testid="stAlert"] { border-radius: 13px; border: 1px solid rgba(74, 130, 81, .16); box-shadow: var(--shadow-sm); }
    [data-testid="stChatMessage"] {
        background: rgba(255,255,255,.86); border: 1px solid rgba(229, 234, 227, .95);
        border-radius: 18px; padding: .75rem 1rem; margin: .7rem 0;
        box-shadow: 0 4px 16px rgba(29, 49, 37, .035);
    }
    [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) {
        background: linear-gradient(135deg, #edf5ed, #f5f8f2); border-color: #e0eadf;
    }
    [data-testid="stChatInput"] { padding-top: .65rem; }
    [data-testid="stChatInput"] textarea {
        border: 1px solid #dfe6df; border-radius: 16px; background: rgba(255,255,255,.97);
        box-shadow: 0 8px 28px rgba(28, 49, 35, .07); transition: border-color .18s ease, box-shadow .18s ease;
    }
    [data-testid="stChatInput"] textarea:focus { border-color: #6e9b76; box-shadow: 0 0 0 3px rgba(85, 140, 94, .12), 0 8px 28px rgba(28,49,35,.07); }
    .workflow { text-align: center; color: #929a91; font-size: .77rem; letter-spacing: .025em; margin: 2.25rem 0 0; }
    .stButton button[kind="primary"] {
        background: linear-gradient(135deg, #347650, #245d40); border: 1px solid rgba(255,255,255,.18);
        border-radius: 11px; font-weight: 700; box-shadow: 0 5px 14px rgba(39, 101, 62, .2);
        transition: transform .18s ease, box-shadow .18s ease;
    }
    .stButton button[kind="primary"]:hover { background: linear-gradient(135deg, #2d6b48, #1d5036); transform: translateY(-1px); box-shadow: 0 8px 20px rgba(39, 101, 62, .26); }
    :focus-visible { outline: 3px solid rgba(72, 132, 82, .45); outline-offset: 2px; }
    @keyframes rise-in { from { opacity: 0; transform: translateY(9px); } to { opacity: 1; transform: translateY(0); } }
    @media (prefers-reduced-motion: reduce) { *, *::before, *::after { scroll-behavior: auto !important; animation-duration: .01ms !important; transition-duration: .01ms !important; } }
    @media (max-width: 640px) {
        .block-container { padding: 2.8rem 1rem 6rem; }
        .hero { margin-bottom: 2rem; }
        .hero h1 { font-size: clamp(2.4rem, 11vw, 3.2rem); }
        .hero p { font-size: .98rem; line-height: 1.65; }
        [data-testid="stFileUploader"] { border-radius: 16px; padding: .7rem; }
        [data-testid="stMetric"] { min-height: 90px; padding: .75rem; }
        [data-testid="stMetricValue"] { font-size: 1.35rem; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="hero">
      <span class="eyebrow">RAG · Retrieval-Augmented Generation</span>
      <h1>Chat with your PDF</h1>
      <p>Upload a PDF and ask as many questions as you like. Answers come only from your document. If it isn’t there, the app will say so.</p>
    </div>
    <div class="section-label">Upload your PDF</div>
    """,
    unsafe_allow_html=True,
)

uploaded_file = st.file_uploader(
    "Choose a PDF",
    type=["pdf"],
    help="PDF files only",
    label_visibility="collapsed",
)

if uploaded_file is None:
    st.markdown(
        '<div class="info-card">Upload a PDF above to get started. College notes, a company policy, a story: anything with selectable text.</div>',
        unsafe_allow_html=True,
    )
    st.chat_input("Upload a PDF first…", disabled=True)
    st.markdown('<div class="workflow">Read → Cut → Store → Search → Ask · Built with RAG</div>', unsafe_allow_html=True)
    st.stop()

file_fingerprint = hashlib.sha256(uploaded_file.getvalue()).hexdigest()
if st.session_state.get("document_fingerprint") != file_fingerprint:
    st.session_state.document_fingerprint = file_fingerprint
    st.session_state.chat_history = []

st.markdown(
    f'<div class="file-card"><span class="file-icon">📄</span><div><div class="file-name">{escape(uploaded_file.name)}</div><div class="file-meta">PDF · {uploaded_file.size / 1024:.0f} KB</div></div></div>',
    unsafe_allow_html=True,
)

try:
    reader = PdfReader(uploaded_file)
    text = "\n".join(page.extract_text() or "" for page in reader.pages).strip()
except Exception as exc:
    st.error(f"Could not read this PDF: {exc}")
    st.stop()

if not text:
    st.error("No selectable text was found. If this is a scanned PDF, run OCR on it and upload the searchable version.")
    st.stop()

# The 200-character overlap keeps context between neighboring chunks.
chunks = [text[i:i + 1000] for i in range(0, len(text), 800) if text[i:i + 1000].strip()]
if not chunks:
    st.error("This PDF did not produce any text chunks to search.")
    st.stop()

metric1, metric2, metric3 = st.columns(3)
metric1.metric("Pages", len(reader.pages))
metric2.metric("Characters", f"{len(text):,}")
metric3.metric("Text chunks", len(chunks))

with st.spinner("Preparing your document for search…"):
    client = chromadb.Client()
    # Every visitor shares this client, so each PDF gets its own collection. With a single one,
    # people using the app at the same time could get answers from each other's documents.
    collection = client.get_or_create_collection(name=f"pdf-{file_fingerprint[:32]}")
    if collection.count() != len(chunks):
        collection.upsert(documents=chunks, ids=[f"chunk-{i}" for i in range(len(chunks))])

st.success("Your PDF is ready. Ask a question below.")

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

for message in st.session_state.chat_history:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

question = st.chat_input("Ask something about your PDF…")
if question:
    st.session_state.chat_history.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("Searching your document…"):
            results = collection.query(query_texts=[question], n_results=min(3, len(chunks)))
            picked = results["documents"][0][:2]
            notes = "\n\n".join(picked)

            api_key = os.getenv("GROQ_API_KEY")
            if not api_key:
                try:
                    api_key = st.secrets.get("GROQ_API_KEY")
                except Exception:
                    api_key = None

            if not api_key:
                answer = "Add your Groq API key as `GROQ_API_KEY` in your environment or Streamlit secrets to enable answers."
            else:
                prompt = f'''Answer only using the notes below. If the answer is not in the notes, say "Not in your notes."\n\nNotes:\n{notes}\n\nQuestion: {question}'''
                try:
                    response = Groq(api_key=api_key).chat.completions.create(
                        model="openai/gpt-oss-20b",
                        messages=[{"role": "user", "content": prompt}],
                    )
                    answer = response.choices[0].message.content
                except Exception as exc:
                    answer = f"I couldn’t get an answer from Groq: {exc}"

        st.markdown(answer)
    st.session_state.chat_history.append({"role": "assistant", "content": answer})

st.markdown('<div class="workflow">Read → Cut → Store → Search → Ask · Built with RAG</div>', unsafe_allow_html=True)
