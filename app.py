
import os
from io import BytesIO
from typing import List, Tuple

import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types
from PIL import Image
from pypdf import PdfReader
import fitz
import pytesseract

load_dotenv()

st.set_page_config(
    page_title="StudyMate AI",
    page_icon="📚",
    layout="wide",
)

st.title("📚 StudyMate AI")
st.caption(
    "Upload PDFs and images, summarize your material, "
    "and ask questions about your studies."
)

# Tesseract OCR configuration (optional)
if os.getenv("TESSERACT_CMD"):
    pytesseract.pytesseract.tesseract_cmd = os.getenv("TESSERACT_CMD")

MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
MAX_CONTEXT_CHARS = 90000
MAX_UPLOAD_MB = 20

SYSTEM_INSTRUCTIONS = """
You are StudyMate AI, a patient tutor and study assistant.

Help with:
- Computer Science
- Programming
- Python, JavaScript and SQL
- Artificial Intelligence and Machine Learning
- Mathematics
- Networking
- Cybersecurity
- Research papers
- University assignments and exam preparation

Instructions:
1. Use uploaded material as the primary source.
2. Explain difficult concepts step by step.
3. Use simple English.
4. If the user writes in Roman Urdu, answer in Roman Urdu.
5. Give practical examples.
6. Create exam notes and practice questions when requested.
7. Clearly distinguish uploaded material from general knowledge.
8. Never invent information from uploaded files.

Cybersecurity:
Support lawful cybersecurity education, defensive security,
authorized labs, vulnerability understanding and secure coding.
Do not provide instructions enabling unauthorized access,
credential theft, malware deployment or real-world harm.
Offer safe alternatives when necessary.
"""


def extract_pdf_text(pdf_bytes: bytes) -> Tuple[str, List[str]]:
    """Extract text from PDF, with optional OCR for scanned pages."""

    text_parts = []
    notes = []

    reader = PdfReader(BytesIO(pdf_bytes))

    for page_number, page in enumerate(reader.pages, start=1):

        page_text = page.extract_text() or ""

        if len(page_text.strip()) < 30:

            try:
                pdf_doc = fitz.open(
                    stream=pdf_bytes,
                    filetype="pdf"
                )

                pix = pdf_doc[page_number - 1].get_pixmap(
                    matrix=fitz.Matrix(1.5, 1.5)
                )

                image = Image.open(
                    BytesIO(pix.tobytes("png"))
                ).convert("RGB")

                ocr_text = pytesseract.image_to_string(image)

                if ocr_text.strip():
                    page_text = ocr_text
                else:
                    notes.append(
                        f"Page {page_number}: No readable text found."
                    )

            except Exception as exc:
                notes.append(
                    f"Page {page_number}: OCR unavailable: {exc}"
                )

        if page_text.strip():
            text_parts.append(
                f"\n[PDF PAGE {page_number}]\n{page_text}"
            )

    return "\n".join(text_parts), notes


def extract_image_text(image_bytes: bytes):

    image = Image.open(
        BytesIO(image_bytes)
    ).convert("RGB")

    try:
        text = pytesseract.image_to_string(image)
    except Exception:
        text = ""

    return text, image


def build_client():

    api_key = os.getenv("GEMINI_API_KEY", "").strip()

    if not api_key:
        return None

    return genai.Client(api_key=api_key)


def prepare_material(uploaded_files):

    text_sections = []
    image_parts = []
    notes = []

    for uploaded in uploaded_files:

        data = uploaded.getvalue()

        if len(data) > MAX_UPLOAD_MB * 1024 * 1024:
            notes.append(
                f"{uploaded.name}: File exceeds 20 MB."
            )
            continue

        suffix = uploaded.name.lower().rsplit(".", 1)[-1]

        if suffix == "pdf":

            try:
                pdf_text, pdf_notes = extract_pdf_text(data)

                text_sections.append(
                    f"\n===== FILE: {uploaded.name} =====\n"
                    f"{pdf_text}"
                )

                notes.extend(pdf_notes)

            except Exception as exc:
                notes.append(
                    f"{uploaded.name}: Could not read PDF: {exc}"
                )

        elif suffix in {"png", "jpg", "jpeg", "webp"}:

            try:
                ocr_text, image = extract_image_text(data)

                image_parts.append(image)

                if ocr_text.strip():

                    text_sections.append(
                        f"\n===== IMAGE: {uploaded.name} =====\n"
                        f"{ocr_text}"
                    )

            except Exception as exc:
                notes.append(
                    f"{uploaded.name}: Could not read image: {exc}"
                )

        else:
            notes.append(
                f"{uploaded.name}: Unsupported file type."
            )

    return (
        "\n".join(text_sections),
        image_parts,
        notes
    )


def ask_model(
    client,
    question: str,
    material_text: str,
    images: List[Image.Image]
):

    if not client:
        raise RuntimeError(
            "Gemini API key is missing. Add GEMINI_API_KEY to .env."
        )

    context = material_text[:MAX_CONTEXT_CHARS]

    if len(material_text) > MAX_CONTEXT_CHARS:
        context += (
            "\n[Only the beginning of the extracted material "
            "was included. Split large PDFs into smaller files.]"
        )

    prompt = f"""
{SYSTEM_INSTRUCTIONS}

UPLOADED STUDY MATERIAL:

{context if context.strip() else "No text extracted."}

USER QUESTION:

{question}

Provide a clear, detailed and accurate answer.

When useful, include:
- Simple explanation
- Step-by-step breakdown
- Real-world example
- Important definitions
- Exam preparation notes
- Practice questions
"""

    contents = [prompt] + images

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=contents,
        config=types.GenerateContentConfig(
            temperature=0.3
        )
    )

    return response.text or "Empty response from AI."


# Sidebar
with st.sidebar:

    st.header("⚙️ Settings")

    st.write(f"AI Model: {MODEL_NAME}")

    st.caption("Powered by Google Gemini API")

    if st.button("Clear Chat History"):
        st.session_state.messages = []
        st.rerun()

    st.divider()

    st.write("Supported files:")
    st.write("PDF, PNG, JPG, JPEG, WEBP")

    st.write("Maximum file size: 20 MB")


# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = []

if "material_signature" not in st.session_state:
    st.session_state.material_signature = None

if "material_text" not in st.session_state:
    st.session_state.material_text = ""

if "material_images" not in st.session_state:
    st.session_state.material_images = []

if "material_notes" not in st.session_state:
    st.session_state.material_notes = []


# Upload files
uploaded_files = st.file_uploader(
    "📂 Upload your study PDFs or pictures",
    type=["pdf", "png", "jpg", "jpeg", "webp"],
    accept_multiple_files=True
)

signature = tuple(
    (f.name, f.size) for f in (uploaded_files or [])
)

if signature != st.session_state.material_signature:

    with st.spinner("Reading your uploaded material..."):

        material_text, material_images, notes = prepare_material(
            uploaded_files or []
        )

        st.session_state.material_text = material_text
        st.session_state.material_images = material_images
        st.session_state.material_notes = notes
        st.session_state.material_signature = signature


if uploaded_files:

    st.success(
        f"{len(uploaded_files)} file(s) uploaded successfully."
    )

    with st.expander("View Uploaded Files"):

        for file in uploaded_files:
            st.write(file.name)

        for note in st.session_state.material_notes:
            st.warning(note)

else:
    st.info(
        "You can also ask general questions without uploading files."
    )


# Quick actions
col1, col2 = st.columns(2)

with col1:

    if st.button(
        "📝 Summarize Material",
        use_container_width=True,
        disabled=not uploaded_files
    ):

        st.session_state.pending_question = (
            "Summarize all uploaded material. Include main topics, "
            "definitions, important points, examples and revision notes."
        )

with col2:

    if st.button(
        "❓ Generate Practice Questions",
        use_container_width=True,
        disabled=not uploaded_files
    ):

        st.session_state.pending_question = (
            "Create 10 practice questions from the uploaded material. "
            "Include MCQs, short questions and answers with explanations."
        )


# Display chat history
for message in st.session_state.messages:

    with st.chat_message(message["role"]):
        st.markdown(message["content"])


# Chat input
question = st.chat_input(
    "Ask anything about your studies or uploaded material..."
)

pending = st.session_state.pop("pending_question", None)

if pending:
    question = pending


if question:

    st.session_state.messages.append({
        "role": "user",
        "content": question
    })

    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):

        try:

            client = build_client()

            with st.spinner("AI is thinking..."):

                answer = ask_model(
                    client,
                    question,
                    st.session_state.material_text,
                    st.session_state.material_images
                )

            st.markdown(answer)

            st.session_state.messages.append({
                "role": "assistant",
                "content": answer
            })

        except Exception as exc:

            st.error(
                f"Could not generate answer: {exc}"
            )

            st.info(
                "Check your API key, internet connection "
                "and Gemini API quota."
            )
