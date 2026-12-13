import argparse
import csv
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
    parser.add_argument(
        "--csv", action="store_true", help="Print the reading log as CSV"
    )
    args = parser.parse_args()
    if args.csv and args.input != "log":
        parser.error("--csv requires the log command")
    try:
        if args.input == "log":
            path = args.home / "reading.sqlite3"
            if args.csv:
                import sys

                writer = csv.writer(sys.stdout, lineterminator="\n")
                writer.writerow(["day", "source_id", "title"])
            if not path.exists():
                if not args.csv:
                    print("No papers logged.")
                return
            with closing(sqlite3.connect(path)) as db:
                for day, key, title in db.execute(
                    "SELECT day, key, title FROM papers ORDER BY day"
                ):
                    if args.csv:
                        writer.writerow([day, key, title])
                    else:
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
