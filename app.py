import streamlit as st

st.set_page_config(
    page_title="Smart Text Summarizer",
    page_icon="📝",
    layout="centered",
)

st.title("📝 Smart Text Summarizer")
st.caption("Paste or upload text — get a summary and key bullet points in one API call.")

with st.sidebar:
    st.header("Settings")
    api_key = st.text_input("Gemini API key", type="password")
    length = st.select_slider("Summary length", options=["Short", "Medium"])
    mode = st.radio("Mode", options=["TL;DR", "Detailed"], horizontal=True)

tab_paste, tab_upload = st.tabs(["Paste text", "Upload file"])

with tab_paste:
    pasted = st.text_area("Your text", height=220)

with tab_upload:
    uploaded = st.file_uploader("PDF or plain text", type=["pdf", "txt", "md"])

summarize_btn = st.button("Summarize", type="primary")
