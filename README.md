# Smart Text Summarizer

Upload or paste text (articles, notes, PDFs) and get a **short summary** plus **bullet key points** — powered by **Streamlit** and **Google Gemini** in a single API call. No vector database, no embeddings.

## Features

- Paste text or upload **PDF / TXT / Markdown**
- **Length**: Short or Medium (slider)
- **Mode**: TL;DR (minimal) or Detailed (more context)
- One Gemini call → structured Summary + Key points

## Setup

```powershell
cd SmartSummarizer
pip install -r requirements.txt
```

Set your API key (optional if you enter it in the app):

```powershell
$env:GEMINI_API_KEY="your-key-here"
```

Run:

```powershell
streamlit run app.py
```

Get a free API key from [Google AI Studio](https://aistudio.google.com/apikey).
