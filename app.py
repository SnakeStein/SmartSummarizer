import os
import re
from typing import Optional

import google.generativeai as genai
import streamlit as st
from pypdf import PdfReader

st.set_page_config(
    page_title="Smart Text Summarizer",
    page_icon="📝",
    layout="centered",
)

st.markdown(
    """
<style>
    .stApp { max-width: 900px; margin: 0 auto; }
    .summary-box {
        background: #f8fafc;
        border-left: 4px solid #6366f1;
        padding: 1rem 1.25rem;
        border-radius: 0 8px 8px 0;
        margin-bottom: 1rem;
    }
    .meta-chip {
        display: inline-block;
        background: #eef2ff;
        color: #4338ca;
        padding: 0.2rem 0.6rem;
        border-radius: 999px;
        font-size: 0.8rem;
        margin-right: 0.4rem;
    }
</style>
""",
    unsafe_allow_html=True,
)

LENGTH_GUIDE = {
    "Short": {
        "summary": "2–4 sentences",
        "bullets": "3–5 bullet points",
    },
    "Medium": {
        "summary": "1 short paragraph (5–8 sentences)",
        "bullets": "6–10 bullet points",
    },
}

MODE_GUIDE = {
    "TL;DR": (
        "Be extremely concise. Focus only on the most important ideas. "
        "Skip background, examples, and minor details."
    ),
    "Detailed": (
        "Be thorough but still readable. Include important context, "
        "definitions, conclusions, and supporting details where relevant."
    ),
}


def extract_pdf_text(uploaded_file) -> Optional[str]:
    try:
        reader = PdfReader(uploaded_file)
        parts = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                parts.append(text)
        return "\n".join(parts).strip() or None
    except Exception as exc:
        st.error(f"Could not read PDF: {exc}")
        return None


def extract_txt_text(uploaded_file) -> Optional[str]:
    raw = uploaded_file.read()
    for encoding in ("utf-8", "latin-1"):
        try:
            return raw.decode(encoding).strip() or None
        except UnicodeDecodeError:
            continue
    st.error("Could not decode text file.")
    return None


def build_prompt(text: str, length: str, mode: str) -> str:
    lg = LENGTH_GUIDE[length]
    return f"""You are a precise document summarizer.

Summarize the following text for a busy reader.

Settings:
- Length: {length} — write a {lg["summary"]} summary.
- Style: {mode} — {MODE_GUIDE[mode]}
- Key points: {lg["bullets"]}, each on its own line starting with "- ".

Output format (use exactly these headings):

## Summary
<your summary here>

## Key points
- point one
- point two
...

Rules:
- Do not invent facts not present in the source.
- If the input is empty or unusable, say so under Summary only.

SOURCE TEXT:
---
{text}
---"""


def summarize_text(text: str, length: str, mode: str, model_name: str) -> str:
    model = genai.GenerativeModel(
        model_name=model_name,
        generation_config={"temperature": 0.3},
    )
    response = model.generate_content(build_prompt(text, length, mode))
    return response.text


def split_sections(markdown: str) -> tuple[str, str]:
    summary_match = re.search(
        r"##\s*Summary\s*\n(.*?)(?=\n##\s*Key points|\Z)",
        markdown,
        re.DOTALL | re.IGNORECASE,
    )
    bullets_match = re.search(
        r"##\s*Key points\s*\n(.*)",
        markdown,
        re.DOTALL | re.IGNORECASE,
    )
    summary = summary_match.group(1).strip() if summary_match else markdown.strip()
    bullets = bullets_match.group(1).strip() if bullets_match else ""
    return summary, bullets


# --- UI ---
st.title("📝 Smart Text Summarizer")
st.caption("Paste or upload text — get a summary and key bullet points in one API call.")

with st.sidebar:
    st.header("Settings")
    api_key = st.text_input(
        "Gemini API key",
        value=os.environ.get("GEMINI_API_KEY", ""),
        type="password",
        help="Get a free key at Google AI Studio.",
    )
    if api_key:
        genai.configure(api_key=api_key)

    st.divider()
    length = st.select_slider(
        "Summary length",
        options=["Short", "Medium"],
        value="Medium",
    )
    mode = st.radio(
        "Mode",
        options=["TL;DR", "Detailed"],
        horizontal=True,
        help="TL;DR is ultra-brief; Detailed keeps more context.",
    )
    model_name = st.selectbox(
        "Model",
        ["gemini-2.0-flash", "gemini-1.5-flash", "gemini-1.5-pro"],
        index=0,
    )

tab_paste, tab_upload = st.tabs(["Paste text", "Upload file"])

source_text = ""

with tab_paste:
    pasted = st.text_area(
        "Your text",
        height=220,
        placeholder="Paste an article, lecture notes, or any text here…",
    )
    if pasted and pasted.strip():
        source_text = pasted.strip()

with tab_upload:
    uploaded = st.file_uploader(
        "PDF or plain text",
        type=["pdf", "txt", "md"],
    )
    if uploaded is not None:
        if uploaded.name.lower().endswith(".pdf"):
            extracted = extract_pdf_text(uploaded)
        else:
            extracted = extract_txt_text(uploaded)
        if extracted:
            source_text = extracted
            st.success(f"Loaded **{uploaded.name}** ({len(extracted):,} characters)")
            with st.expander("Preview extracted text"):
                st.text(extracted[:3000] + ("…" if len(extracted) > 3000 else ""))

if source_text:
    st.caption(f"Ready to summarize · {len(source_text):,} characters")
else:
    st.info("Paste text or upload a file to summarize.")

col1, col2 = st.columns(2)
with col1:
    summarize_btn = st.button("Summarize", type="primary", use_container_width=True)
with col2:
    if st.button("Clear", use_container_width=True):
        st.session_state.pop("last_result", None)
        st.rerun()

MAX_CHARS = 500_000
if source_text and len(source_text) > MAX_CHARS:
    st.warning(
        f"Text is very long ({len(source_text):,} chars). "
        f"Using the first {MAX_CHARS:,} characters."
    )
    source_text = source_text[:MAX_CHARS]

if summarize_btn:
    if not api_key:
        st.error("Add your Gemini API key in the sidebar.")
    elif not source_text.strip():
        st.warning("Nothing to summarize yet.")
    else:
        with st.spinner("Summarizing…"):
            try:
                raw = summarize_text(source_text, length, mode, model_name)
                summary, bullets = split_sections(raw)
                st.session_state["last_result"] = {
                    "raw": raw,
                    "summary": summary,
                    "bullets": bullets,
                    "length": length,
                    "mode": mode,
                }
            except Exception as exc:
                st.error(f"Summarization failed: {exc}")

if result := st.session_state.get("last_result"):
    st.divider()
    st.markdown(
        f'<span class="meta-chip">{result["length"]}</span>'
        f'<span class="meta-chip">{result["mode"]}</span>',
        unsafe_allow_html=True,
    )
    st.subheader("Summary")
    st.markdown(f'<div class="summary-box">{result["summary"]}</div>', unsafe_allow_html=True)
    st.subheader("Key points")
    st.markdown(result["bullets"])
    with st.expander("Full model response"):
        st.markdown(result["raw"])
