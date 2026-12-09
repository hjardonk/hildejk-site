#!/usr/bin/env python3
"""Write cv/publications.tex from publications/index.html.

The publications page is the reviewed list (the monthly OpenAlex check only
suggests changes; you merge them). This script turns each section of that
page into a LaTeX list, so the CV PDF always shows the same papers as the
website. It defines one command per section; cv/hjk_cv.tex decides where each
list goes:

    \\pubsJournal  \\pubsConference  \\pubsPreprint  \\pubsBooks  \\pubsThesis

Optional notes (shown as footnotes) live in cv/publication-notes.txt, one per
line, as "DOI = note text".

Run from the repository root:  python3 .github/scripts/cv_publications.py
"""
import html
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAGE = ROOT / "publications" / "index.html"
OUT = ROOT / "cv" / "publications.tex"
NOTES = ROOT / "cv" / "publication-notes.txt"

SECTIONS = {  # id on the web page -> LaTeX command name
    "journal": "pubsJournal",
    "conference": "pubsConference",
    "preprint": "pubsPreprint",
    "books": "pubsBooks",
    "thesis": "pubsThesis",
}

# Beyond Latin-1 and Latin Extended-A (Ś, Ł, Č, ő, ...), the characters pdflatex
# with [utf8]{inputenc} and [T1]{fontenc} handles directly.
SAFE_EXTRA = set("–—‘’“”·…")


def tex_escape(text):
    repl = {
        "\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$",
        "#": r"\#", "_": r"\_", "{": r"\{", "}": r"\}",
        "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
    }
    return "".join(repl.get(c, c) for c in text)


def url_escape(url):
    return url.replace("\\", "/").replace("%", r"\%").replace("#", r"\#")


class Entries(HTMLParser):
    """Collects the <li> entries of each publication section as LaTeX."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.section = None
        self.entries = {k: [] for k in SECTIONS}
        self.cur = None      # dict for the <li> being read
        self.field = None    # 'title' | 'authors' | 'venue'
        self.stack = []      # open inline tags inside a field
        self.href = None
        self.link_text = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "h2" and a.get("id") in SECTIONS:
            self.section = a["id"]
        elif tag == "li" and self.section:
            self.cur = {"title": "", "authors": "", "venue": "", "doi": None, "pdf": None}
        elif tag == "div" and self.cur is not None:
            cls = a.get("class", "")
            self.field = {"pub-title": "title", "pub-authors": "authors",
                          "pub-venue": "venue"}.get(cls)
        elif self.field:
            if tag == "a":
                self.href = a.get("href")
                if "pdf" in a.get("class", ""):
                    self.link_text = "pdf"
                elif self.field == "title":
                    self.cur["doi"] = self.href
                    self.link_text = "title"
                else:
                    self.link_text = "other"
            elif tag == "i":
                self.cur[self.field] += r"\emph{"
            elif tag == "b":
                self.cur[self.field] += r"\textbf{"
            elif tag == "sub":
                self.cur[self.field] += r"\textsubscript{"
            elif tag == "sup":
                self.cur[self.field] += r"\textsuperscript{"
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag == "li" and self.cur is not None:
            self.entries[self.section].append(self.cur)
            self.cur = None
        elif tag == "ol":
            self.section = None
        elif tag == "div":
            self.field = None
            self.stack = []
        elif self.field and self.stack and self.stack[-1] == tag:
            self.stack.pop()
            if tag == "a":
                if self.link_text == "pdf":
                    self.cur["pdf"] = self.href
                self.link_text = None
            elif tag in ("i", "b", "sub", "sup"):
                self.cur[self.field] += "}"

    def handle_data(self, data):
        if not self.field or self.cur is None:
            return
        if self.link_text == "pdf":
            return  # the "PDF" link text is added back below
        self.cur[self.field] += tex_escape(data)


def tidy(text):
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"\s*·\s*$", "", text)  # drop the separator left before a removed PDF link
    return text


def join_authors(authors):
    names = [n.strip() for n in authors.split(",") if n.strip()]
    if len(names) <= 2:
        return " and ".join(names)
    return ", ".join(names[:-1]) + ", and " + names[-1]


def read_notes():
    notes = {}
    if NOTES.exists():
        for line in NOTES.read_text(encoding="utf8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                doi, note = line.split("=", 1)
                notes[doi.strip().lower()] = note.strip()
    return notes


def doi_key(url):
    if not url:
        return None
    m = re.search(r"10\.\d{4,9}/\S+", url)
    return m.group(0).lower() if m else None


def format_entry(e, notes):
    title = tidy(e["title"])
    if e["doi"]:
        title = r"\href{%s}{%s}" % (url_escape(e["doi"]), title)
    authors = join_authors(tidy(e["authors"]))
    parts = [authors + "," if authors else "", "``" + title + ",''", tidy(e["venue"])]
    item = " ".join(p for p in parts if p).rstrip(".") + "."
    if e["pdf"]:
        item += r" \href{%s}{[PDF]}" % url_escape(e["pdf"])
    note = notes.get(doi_key(e["doi"]))
    if note:
        item += r"\footnote{%s}" % tex_escape(note)
    return item


def main():
    parser = Entries()
    parser.feed(PAGE.read_text(encoding="utf8"))
    notes = read_notes()

    out = ["% Generated by .github/scripts/cv_publications.py from publications/index.html.",
           "% Do not edit by hand: change the publications page instead.", ""]
    for sec, cmd in SECTIONS.items():
        items = parser.entries[sec]
        out.append(r"\newcommand{\%sCount}{%d}" % (cmd, len(items)))
        if not items:  # an empty list is a LaTeX error, so define an empty command
            out.append(r"\newcommand{\%s}{}" % cmd)
            out.append("")
            continue
        out.append(r"\newcommand{\%s}{%%" % cmd)
        out.append(r"\begin{etaremune}")
        for e in items:
            out.append(r"\item " + format_entry(e, notes))
        out.append(r"\end{etaremune}}")
        out.append("")
    text = "\n".join(out)

    odd = sorted({c for c in text if ord(c) > 0x17F and c not in SAFE_EXTRA})
    if odd:
        print("Warning: characters pdflatex may not handle:", " ".join(odd), file=sys.stderr)
    empty = [s for s, cmd in SECTIONS.items() if not parser.entries[s]]
    if empty:
        print("Warning: no entries found for:", ", ".join(empty), file=sys.stderr)

    OUT.write_text(text, encoding="utf8")
    counts = ", ".join(f"{s} {len(parser.entries[s])}" for s in SECTIONS)
    print(f"Wrote {OUT.relative_to(ROOT)} ({counts})")


if __name__ == "__main__":
    main()
