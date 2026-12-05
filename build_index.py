"""Rebuild the index tables of the notes site from the folders on disk.

- Root index.html lists every subject: a top-level folder with .html pages in it
  (hidden folders and templates/ are skipped). A subject folder without an
  index.html gets one made from templates/subject-index-template.html. The
  subject's full name is the first part of the eyebrow line on its index page;
  edit that line to set it (the script never rewrites it).
- Each SUBJECT/index.html lists every other .html page in that folder. The title
  comes from the page's <h1>. "Chapter N" pages are sorted by number, then
  "Appendix X" pages, then anything else by title.

Only the part between NOTES START and NOTES END of each index page is rewritten.
Runs with the standard library only:  python build_index.py
A GitHub Action (.github/workflows/build-index.yml) runs it on every push.
"""
import re
import sys
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
SKIP_DIRS = {"templates"}
BODY_RE = re.compile(r"(<!-- =+ NOTES START =+ -->).*?(<!-- =+ NOTES END =+ -->)", re.S)
COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
TAG_RE = re.compile(r"<[^>]+>")
NUMBERED_RE = re.compile(r"^(Chapter|Appendix)\s+([0-9]+|[A-Z])\b\s*(?:&mdash;|&ndash;|[—–:\-])?\s*(.*)$", re.S)


def first(pattern, html):
    m = re.search(pattern, COMMENT_RE.sub("", html), re.S)
    return TAG_RE.sub("", m.group(1)).strip() if m else ""


def page_entry(path):
    title = first(r"<h1>(.*?)</h1>", path.read_text(encoding="utf-8")) or path.stem
    m = NUMBERED_RE.match(title)
    if not m:
        return (2, 0, title.lower()), "", title, path.name
    kind, num, rest = m.groups()
    if kind == "Chapter":
        key = (0, int(num), path.name.lower())
    else:
        key = (1, int(num) if num.isdigit() else ord(num), path.name.lower())
    return key, num, rest.strip() or title, path.name


def table(head, rows):
    return ('<div class="table-wrap"><table><thead><tr>'
            + "".join(f"<th>{h}</th>" for h in head)
            + "</tr></thead><tbody>\n"
            + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>\n" for r in rows)
            + "</tbody></table></div>")


def write_body(index, body):
    html = index.read_text(encoding="utf-8")
    if not BODY_RE.search(html):
        sys.exit(f"{index}: NOTES START / NOTES END markers not found")
    new = BODY_RE.sub(lambda m: f"{m.group(1)}\n\n{body}\n\n{m.group(2)}", html, count=1)
    if new != html:
        index.write_text(new, encoding="utf-8", newline="\n")
        print("updated", index.relative_to(ROOT).as_posix())
    else:
        print("unchanged", index.relative_to(ROOT).as_posix())


def build_subject(folder):
    pages = sorted(page_entry(p) for p in folder.glob("*.html") if p.name != "index.html")
    rows = [(num, f'<a href="{quote(name)}">{title}</a>') for _, num, title, name in pages]
    write_body(folder / "index.html", "<h2>Chapters</h2>\n" + table(["Chapter", "Title"], rows))


def create_subject_index(folder):
    """A folder of notes without an index.html gets one from the subject template."""
    html = (ROOT / "templates" / "subject-index-template.html").read_text(encoding="utf-8")
    html = html.replace("Full subject name &middot; Course code or term", folder.name)
    html = html.replace("SUBJECT", folder.name)
    (folder / "index.html").write_text(html, encoding="utf-8", newline="\n")
    print("created", f"{folder.name}/index.html")


def build_root():
    rows = []
    for folder in sorted(ROOT.iterdir(), key=lambda p: p.name.lower()):
        if not folder.is_dir() or folder.name.startswith(".") or folder.name in SKIP_DIRS:
            continue
        index = folder / "index.html"
        if not index.exists():
            if not any(folder.glob("*.html")):
                continue
            create_subject_index(folder)
        build_subject(folder)
        eyebrow = first(r'<p class="eyebrow">(.*?)</p>', index.read_text(encoding="utf-8"))
        full = eyebrow.split("&middot;")[0].strip()
        label = f"{folder.name} &ndash; {full}" if full and full != folder.name else folder.name
        rows.append((f'<a href="{quote(folder.name)}/index.html">{label}</a>', f"<code>{folder.name}/</code>"))
    write_body(ROOT / "index.html", "<h2>Subjects</h2>\n" + table(["Subject", "Folder"], rows))


if __name__ == "__main__":
    build_root()
