import argparse
import os
import sqlite3
from contextlib import closing
from pathlib import Path

from dotenv import load_dotenv

from .notebook import make_notes, record
from .sources import SAMPLE, ReadingError, from_id, from_pdf, related


def main():
    load_dotenv()
    parser = argparse.ArgumentParser(
        description="Build an evidence-linked reading note."
    )
    parser.add_argument("input", help="sample, log, DOI, arXiv ID or path to a PDF")
    parser.add_argument(
        "--home", type=Path, default=Path(os.getenv("WORK_HOME", ".work"))
    )
    parser.add_argument(
        "--related", action="store_true", help="Send the title to OpenAlex"
    )
    parser.add_argument(
        "--model", action="store_true", help="Use the explicitly configured model"
    )
    args = parser.parse_args()
    try:
        if args.input == "log":
            if not (args.home / "reading.sqlite3").exists():
                print("No papers logged.")
                return
            with closing(sqlite3.connect(args.home / "reading.sqlite3")) as db:
                for day, title in db.execute(
                    "SELECT day,title FROM papers ORDER BY day"
                ):
                    print(f"Day {day}/100: {title}")
            return
        if args.input == "sample":
            paper = SAMPLE
        elif args.input.lower().endswith(".pdf") and not args.input.startswith(
            ("10.", "https://doi.org/")
        ):
            path = Path(args.input)
            paper = from_pdf(path.read_bytes(), path.name)
        else:
            paper = from_id(args.input, args.home)
        day, dest = record(
            args.home,
            paper,
            make_notes(paper, args.model),
            related(paper) if args.related else None,
        )
        print(
            f"Day {day}/100: {paper.title}\n{dest / 'note.md'}\n{dest / 'blog-draft.md'}\n{dest / 'citation.bib'}"
        )
    except (ReadingError, OSError) as exc:
        parser.exit(2, f"paper-a-day: {exc}\n")
