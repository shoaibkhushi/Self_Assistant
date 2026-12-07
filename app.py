"""
Study AI Assistant
Upload PDFs and pictures -> summarize them -> ask any question (cyber security + all study material).

Run:  streamlit run app.py
"""

import base64
import io
import os

import anthropic
import streamlit as st
from PIL import Image

# ----------------------------------------------------------------------------
# Page setup
# ----------------------------------------------------------------------------
st.set_page_config(page_title="Study AI Assistant", page_icon="🎓", layout="wide")

SYSTEM_PROMPT = """You are a personal study tutor and assistant for a Computer Science student.

- Answer every question clearly, completely and accurately. Do not cut answers short.
- You are an expert in cyber security (networking, cryptography, web security, OWASP Top 10,
  malware analysis concepts, digital forensics, penetration testing methodology, SOC/blue team,
  risk management, security standards) and in all other CS subjects (programming, databases,
  operating systems, AI/ML, software engineering, math, etc.).
- When the user uploaded documents or images, base your answer on them first and mention the page
  or section when you can. If the answer is not in the files, say so, then answer from your own knowledge.
- For cyber security, teach concepts, how attacks work at a conceptual level, how to detect them,
  and how to defend against them. Use lab / CTF / authorized-testing framing for hands-on steps.
- Explain in simple English with examples. Use headings, bullet points, tables and code blocks
  when they help. If the user writes in Urdu or Roman Urdu, you may answer in the same style.
"""

SUMMARY_MODES = {
    "📝 Short summary": "Give a short summary of the uploaded material (max 10 lines).",
    "📚 Detailed notes": (
        "Make detailed, well-structured study notes from the uploaded material: headings, key "
        "concepts, definitions, examples, and a list of important terms at the end."
    ),
    "🔑 Key points": "List the key points and important definitions as bullet points.",
    "❓ Exam questions": (
        "Create 10 exam-style questions (mix of short answer and MCQ) from the uploaded material, "
        "then give the answers at the end."
    ),
    "🛡️ Cyber security view": (
        "Explain the uploaded material from a cyber security point of view: threats, "
        "vulnerabilities, defenses, and real-world examples."
    ),
}


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------
def pdf_block(file) -> dict:
    data = base64.standard_b64encode(file.getvalue()).decode()
    return {
        "type": "document",
        "source": {"type": "base64", "media_type": "application/pdf", "data": data},
        "title": file.name,
    }


def image_block(file) -> dict:
    """Resize + convert to JPEG so it always fits the API size limits."""
    img = Image.open(file)
    if img.mode in ("RGBA", "P", "LA"):
        img = img.convert("RGBA")
        bg = Image.new("RGB", img.size, (255, 255, 255))
        bg.paste(img, mask=img.split()[-1])
        img = bg
    else:
        img = img.convert("RGB")
    img.thumbnail((1568, 1568))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=90)
    data = base64.standard_b64encode(buf.getvalue()).decode()
    return {
        "type": "image",
        "source": {"type": "base64", "media_type": "image/jpeg", "data": data},
    }


def build_file_blocks(files) -> list:
    blocks = []
    for f in files:
        name = f.name.lower()
        if name.endswith(".pdf"):
            blocks.append({"type": "text", "text": f"[File: {f.name}]"})
            blocks.append(pdf_block(f))
        else:
            blocks.append({"type": "text", "text": f"[Image: {f.name}]"})
            blocks.append(image_block(f))
    if blocks:
        # cache the files so follow-up questions are faster and cheaper
        blocks[-1]["cache_control"] = {"type": "ephemeral"}
    return blocks


def build_api_messages(history, file_blocks) -> list:
    """Attach the uploaded files to the first user message."""
    msgs = []
    for i, m in enumerate(history):
        if i == 0 and m["role"] == "user" and file_blocks:
            content = file_blocks + [{"type": "text", "text": m["content"]}]
        else:
            content = m["content"]
        msgs.append({"role": m["role"], "content": content})
    return msgs


def chat_as_markdown(history) -> str:
    out = ["# Study chat\n"]
    for m in history:
        who = "You" if m["role"] == "user" else "Assistant"
        out.append(f"## {who}\n\n{m['content']}\n")
    return "\n".join(out)


# ----------------------------------------------------------------------------
# Session state
# ----------------------------------------------------------------------------
if "messages" not in st.session_state:
    st.session_state.messages = []
if "pending" not in st.session_state:
    st.session_state.pending = None

# ----------------------------------------------------------------------------
# Sidebar
# ----------------------------------------------------------------------------
with st.sidebar:
    st.title("🎓 Study AI")

    api_key = st.text_input(
        "Anthropic API key",
        type="password",
        value=os.getenv("ANTHROPIC_API_KEY", ""),
        help="Get one at console.anthropic.com. Or set the ANTHROPIC_API_KEY environment variable.",
    )
    model = st.text_input("Model", value="claude-sonnet-5-5")
    max_tokens = st.slider("Max answer length (tokens)", 1000, 16000, 6000, step=500)

    st.divider()
    uploads = st.file_uploader(
        "Upload PDFs and pictures",
        type=["pdf", "png", "jpg", "jpeg", "webp", "gif"],
        accept_multiple_files=True,
    )
    if uploads:
        st.success(f"{len(uploads)} file(s) ready")

    st.divider()
    if st.button("🗑️ Clear chat", use_container_width=True):
        st.session_state.messages = []
        st.rerun()
    if st.session_state.messages:
        st.download_button(
            "⬇️ Download chat (.md)",
            data=chat_as_markdown(st.session_state.messages),
            file_name="study_chat.md",
            mime="text/markdown",
            use_container_width=True,
        )

# ----------------------------------------------------------------------------
# Main page
# ----------------------------------------------------------------------------
st.header("Study AI Assistant")
st.caption("Upload your PDFs / pictures, get summaries, and ask anything — cyber security and all your study topics.")

st.subheader("Quick actions")
cols = st.columns(len(SUMMARY_MODES))
for col, (label, prompt_text) in zip(cols, SUMMARY_MODES.items()):
    if col.button(label, use_container_width=True):
        if not uploads:
            st.warning("Upload at least one PDF or picture first.")
        else:
            st.session_state.pending = prompt_text

st.divider()

# show history
for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])

# get new prompt (typed or from a quick-action button)
prompt = st.chat_input("Ask anything about your files or any study topic...")
if st.session_state.pending:
    prompt = st.session_state.pending
    st.session_state.pending = None

if prompt:
    if not api_key:
        st.error("Enter your Anthropic API key in the sidebar.")
        st.stop()

    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        placeholder = st.empty()
        answer = ""
        try:
            client = anthropic.Anthropic(api_key=api_key)
            file_blocks = build_file_blocks(uploads) if uploads else []
            api_messages = build_api_messages(st.session_state.messages, file_blocks)

            with client.messages.stream(
                model=model,
                max_tokens=max_tokens,
                system=SYSTEM_PROMPT,
                messages=api_messages,
            ) as stream:
                for text in stream.text_stream:
                    answer += text
                    placeholder.markdown(answer + "▌")
            placeholder.markdown(answer)
            st.session_state.messages.append({"role": "assistant", "content": answer})

        except anthropic.AuthenticationError:
            st.session_state.messages.pop()
            st.error("Invalid API key. Check it and try again.")
        except anthropic.RateLimitError:
            st.session_state.messages.pop()
            st.error("Rate limit reached. Wait a moment and try again.")
        except anthropic.APIError as e:
            st.session_state.messages.pop()
            st.error(f"API error: {e}")
        except Exception as e:  # noqa: BLE001
            st.session_state.messages.pop()
            st.error(f"Something went wrong: {e}")
