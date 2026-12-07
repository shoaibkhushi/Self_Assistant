# 🎓 Study AI Assistant

Upload your **PDFs and pictures**, get **summaries**, and ask **any question** about them — cyber security and all your other study material.

## Features

- Upload multiple PDFs and images (PNG, JPG, WEBP, GIF) at once
- One-click quick actions:
  - Short summary
  - Detailed study notes
  - Key points
  - Exam questions with answers
  - Cyber security view
- Chat with your files: ask follow-up questions, no question limit set by the app
- Also answers general study questions with no file uploaded
- Works with Roman Urdu / Urdu / English
- Streaming answers (text appears live)
- Download the whole chat as a `.md` file

## Setup

**1. Install Python 3.10+**, then install the packages:

```bash
pip install streamlit anthropic pillow
```

**2. Get an API key** from https://console.anthropic.com and (optional) set it once:

```bash
# Windows (PowerShell)
$env:ANTHROPIC_API_KEY="your_key_here"

# Linux / macOS
export ANTHROPIC_API_KEY="your_key_here"
```

You can also just paste the key in the app sidebar.

**3. Run the app:**

```bash
streamlit run app.py
```

It opens at http://localhost:8501

## How to use

1. Paste your API key in the sidebar (if you did not set the environment variable).
2. Upload one or more PDFs / pictures in the sidebar.
3. Click a quick action (e.g. **Detailed notes**) or type your own question in the chat box.
4. Keep asking follow-up questions. Use **Clear chat** to start fresh and **Download chat** to save your notes.

## Example questions

- "Summarize this chapter in simple words."
- "Explain SQL injection from this PDF with an example and how to prevent it."
- "What is in this screenshot? Explain the network diagram."
- "Make 20 MCQs on cryptography from this file."
- "Difference between symmetric and asymmetric encryption?" (no file needed)

## Important notes

- **"No limit" in the app, not in the API.** The app has no question limit, but the Claude API is billed by usage. Your key's credits and rate limits still apply.
- **PDF size:** up to about 32 MB and 100 pages per request. For bigger books, split the PDF into chapters.
- **Images** are resized automatically before sending.
- **Scanned PDFs** (pages as pictures) work too.
- The model name is editable in the sidebar. If a model is not available on your account, change it to another Claude model.
- Your API key stays on your computer. Do not share it or upload it to GitHub.

## Troubleshooting

| Problem | Fix |
|---|---|
| `Invalid API key` | Re-copy the key from console.anthropic.com |
| `Rate limit reached` | Wait a minute, or upload fewer/smaller files |
| `model not found` | Change the model name in the sidebar |
| `ModuleNotFoundError` | Run `pip install streamlit anthropic pillow` again |
| PDF too large | Split it into smaller PDFs |

## Project files

```
app.py      -> the whole app
README.md   -> this file
```

## Ideas to extend later

- Save chat history to a database (SQLite / MySQL)
- Add login for multiple users
- Export notes to PDF / Word
- Flashcards and quiz mode
