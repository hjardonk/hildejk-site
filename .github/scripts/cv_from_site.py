#!/usr/bin/env python3
"""Write the CV's generated lists from the website pages.

The website is the single place to edit. This script turns three pages into
LaTeX that cv/hjk_cv.tex reads with \\input, so the CV PDF always matches:

  publications/index.html -> cv/publications.tex
      \\pubsJournal  \\pubsConference  \\pubsPreprint  \\pubsBooks  \\pubsThesis
      (each a numbered list; footnotes for single papers live in
      cv/publication-notes.txt, one per line, as "DOI = note text")
  mentoring/index.html    -> cv/mentoring.tex
      \\studentsPhD  \\studentsMaster  \\studentsBachelor
  teaching/index.html     -> cv/teaching.tex
      \\coursesRUG

The student and course commands hold only \\item lines, so cv/hjk_cv.tex can
add CV-only items after them inside the same list.

Run from the repository root:  python3 .github/scripts/cv_from_site.py
"""
import html
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAGE = ROOT / "publications" / "index.html"
OUT = ROOT / "cv" / "publications.tex"
MENTORING = ROOT / "mentoring" / "index.html"
TEACHING = ROOT / "teaching" / "index.html"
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


def write_publications():
    parser = Entries()
    parser.feed(PAGE.read_text(encoding="utf8"))
    notes = read_notes()

    out = ["% Generated by .github/scripts/cv_from_site.py from publications/index.html.",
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


# ---------- Mentoring and teaching ----------

INSTITUTIONS = {
    "RUG": "University of Groningen",
    "TUM": "Technical University of Munich",
    "RUG-UAM": "University of Groningen and Autonomous Metropolitan University (UAM), Mexico",
}
STUDENT_SECTIONS = {"PhD students": "studentsPhD", "Master students": "studentsMaster",
                    "Bachelor students": "studentsBachelor"}
COURSE_KINDS = {"Bachelor courses": "Bachelor course", "Master courses": "Master course",
                "Project-based courses": "Project course"}


def text_of(fragment):
    """Plain text of an HTML fragment, LaTeX-escaped."""
    return tex_escape(html.unescape(re.sub(r"<[^>]+>", "", fragment)).strip())


def h3_lists(page):
    """Yield (h3 heading, [li inner HTML]) for each <h3> followed by a <ul>."""
    body = page.split("Page content starts here", 1)[-1]
    for m in re.finditer(r"<h3>(.*?)</h3>\s*<ul>(.*?)</ul>", body, re.S):
        items = re.findall(r"<li>(.*?)</li>", m.group(2), re.S)
        yield html.unescape(m.group(1)).strip(), items


def initials(name):
    """'Holger Waalkens' -> 'H. Waalkens'; names already abbreviated stay."""
    first, _, rest = name.strip().partition(" ")
    if not rest or first.endswith("."):
        return name.strip()
    return first[0] + ". " + rest


def people(text):
    return [n for n in re.split(r",\s*|\s+and\s+", text) if n.strip()]


def notes_of(li):
    """'main supervisor' and 'with' names from the grey note of an entry."""
    m = re.search(r'<span class="muted">(.*?)</span>', li, re.S)
    main, others, rest = [], [], []
    for part in (html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).split("·") if m else []):
        part = part.strip()
        if part.startswith("main supervisor:"):
            main = people(part.split(":", 1)[1])
        elif part.startswith("with "):
            others = people(part[5:])
        elif part:
            rest.append(part)
    return main, others, rest


def with_clause(names):
    names = [tex_escape(initials(n)).replace(". ", ".~", 1) for n in names]  # keep "M. Cao" on one line
    if not names:
        return ""
    joined = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
    return " (with %s)" % joined


def thesis_link(li):
    m = re.search(r'<a href="([^"]+)">thesis</a>', li)
    return m.group(1) if m else None


def phd_item(li):
    name = text_of(re.search(r"<b>(.*?)</b>", li, re.S).group(1))
    paren = re.search(r"</b>\s*\(([^)]*)\)", li)
    parts = [x.strip() for x in paren.group(1).split(",")] if paren else []
    inst = INSTITUTIONS.get(parts[0], parts[0]) if parts else ""
    years = parts[1].replace("–", "--") if len(parts) > 1 else ""
    graduated = any(x.startswith("graduated") for x in parts)
    main, others, _ = notes_of(li)
    marks = [m for m, on in (("*", graduated), (r"\dagger", not main)) if on]
    mark = "$^{%s}$" % ",".join(marks) if marks else ""
    fields = ", ".join(x for x in (name, tex_escape(inst), years) if x)
    item = r"\item " + mark + fields + with_clause(main + others)
    link = thesis_link(li)
    if link:
        item += r" \href{%s}{[thesis]}" % url_escape(link)
    return item


def thesis_item(li):
    m = re.search(r"<b>(.*?)</b>\s*,?\s*(.*?)\s*(?:<span|$)", li, re.S)
    name, title = text_of(m.group(1)), text_of(m.group(2))
    link = thesis_link(li)
    if link:
        title = r"\href{%s}{%s}" % (url_escape(link), title)
    main, others, rest = notes_of(li)
    where = tex_escape(", ".join(rest))
    item = r"\item %s. ``%s'', %s" % (name, title, where)
    if main:
        item += " (main supervisor: %s)" % ", ".join(tex_escape(initials(n)).replace(". ", ".~", 1) for n in main)
    return item + with_clause(others) + "."


def course_item(li, kind):
    m = re.search(r"<b>(.*?)</b>\s*\(([^)]*)\)", li, re.S)
    return r"\item %s (%s, %s)" % (text_of(m.group(1)), kind, tex_escape(m.group(2)))


def write_lists(out, header, lists):
    lines = ["% Generated by .github/scripts/cv_from_site.py from " + header + ".",
             "% Do not edit by hand: change that page instead.", ""]
    for cmd, items in lists.items():
        if not items:
            print(f"Warning: no entries found for \\{cmd}", file=sys.stderr)
        lines.append(r"\newcommand{\%s}{%%" % cmd)
        lines += items
        lines += ["}", ""]
    out.write_text("\n".join(lines), encoding="utf8")
    counts = ", ".join(f"{c} {len(i)}" for c, i in lists.items())
    print(f"Wrote {out.relative_to(ROOT)} ({counts})")


def write_mentoring():
    lists = {cmd: [] for cmd in STUDENT_SECTIONS.values()}
    for heading, items in h3_lists(MENTORING.read_text(encoding="utf8")):
        cmd = STUDENT_SECTIONS.get(heading)
        if cmd:
            make = phd_item if cmd == "studentsPhD" else thesis_item
            lists[cmd] = [make(li) for li in items]
    write_lists(ROOT / "cv" / "mentoring.tex", "mentoring/index.html", lists)


def write_teaching():
    items = []
    for heading, lis in h3_lists(TEACHING.read_text(encoding="utf8")):
        kind = COURSE_KINDS.get(heading)
        if kind:
            items += [course_item(li, kind) for li in lis]
    write_lists(ROOT / "cv" / "teaching.tex", "teaching/index.html", {"coursesRUG": items})


def main():
    write_publications()
    write_mentoring()
    write_teaching()


if __name__ == "__main__":
    main()
