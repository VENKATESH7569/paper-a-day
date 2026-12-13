import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from paperaday.notebook import make_notes, record
from paperaday.sources import SAMPLE, ReadingError, from_id, from_pdf, related

load_dotenv()
st.set_page_config(page_title="Paper a Day | Reading notebook")
st.title("Paper a Day")
st.write("Keep the result, its limits, and the page that supports it together.")
mode = st.radio(
    "Paper source", ["Synthetic example", "arXiv or DOI", "Local PDF"], horizontal=True
)
identifier = st.text_input("Paper identifier") if mode == "arXiv or DOI" else ""
upload = (
    st.file_uploader("PDF with selectable text", type="pdf")
    if mode == "Local PDF"
    else None
)
with st.expander("Optional services"):
    use_related = st.checkbox("Send the title to OpenAlex for related work")
    model = st.checkbox("Send the source text to the configured model")
if st.button(
    "Run example" if mode == "Synthetic example" else "Prepare reading note",
    type="primary",
):
    try:
        home = Path(os.getenv("WORK_HOME", ".work"))
        if mode == "Local PDF" and not upload:
            raise ReadingError("Choose a PDF first.")
        paper = (
            SAMPLE
            if mode == "Synthetic example"
            else (
                from_pdf(upload.getvalue(), upload.name)
                if mode == "Local PDF"
                else from_id(identifier, home)
            )
        )
        day, dest = record(
            home,
            paper,
            make_notes(paper, model),
            related(paper) if use_related else None,
        )
        st.session_state["reading"] = (day, dest, paper.title)
    except ReadingError as exc:
        st.session_state.pop("reading", None)
        st.error(str(exc))
if "reading" in st.session_state:
    day, dest, title = st.session_state["reading"]
    st.subheader(f"Day {day}/100: {title}")
    links = st.columns(3)
    for col, label, name in zip(
        links,
        ["Reading note", "Blog draft", "BibTeX"],
        ["note.md", "blog-draft.md", "citation.bib"],
    ):
        col.download_button(label, (dest / name).read_bytes(), file_name=name)
    sections = (dest / "note.md").read_text(encoding="utf-8").split("\n## ")[1:]
    for section in sections:
        heading, _, body = section.partition("\n")
        st.subheader(heading)
        st.text(body.strip())
