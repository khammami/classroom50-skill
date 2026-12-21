#!/usr/bin/env python3
"""Build references/wiki-index.md: a page table plus a heading outline (line ranges and anchors) of the
bundled wiki mirror, so a question can be routed to the right lines without reading whole pages.

Usage:   python3 build_index.py [--wiki DIR] [--out FILE] [--check]
         --check  write nothing; exit 1 if the existing index is out of date
Run it again after every refresh of references/official-wiki. Standard library only.
"""
from __future__ import annotations

import argparse
import re
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
NOT_PAGES = {"MIRROR-README.md"}  # .md files in the mirror folder that are not wiki pages

PAGE_ORDER = [
    "Home", "Prerequisites-and-GitHub-Education", "How-Classroom-50-Works", "Quickstart",
    "Web-Teacher-Guide", "CLI-Teacher-Guide", "Staff-TAs-and-Multiple-Teachers",
    "Course-Lifecycle-and-End-of-Term", "Autograding-Basics", "Autograder-Recipes", "Advanced-Autograding",
    "Managing-Actions-Cost", "Web-Student-Guide", "CLI-Student-Guide", "gh-teacher", "gh-student",
    "Installation", "Assignment-Templates", "GitHub-Integration", "Known-Limitations", "FAQ",
    "Troubleshooting", "Glossary", "Teacher-Guide", "Autograders", "_Sidebar",
]
HINTS = {
    "Home": "landing page: what Classroom 50 is, links to every guide",
    "Prerequisites-and-GitHub-Education": "what you need first: GitHub plan, Education benefits, Enterprise and network notes",
    "How-Classroom-50-Works": "architecture: repositories, teams, rulesets, Pages, tokens",
    "Quickstart": "your first classroom, start to finish",
    "Web-Teacher-Guide": "teacher guide for the web app: classroom, roster, assignments, submissions",
    "CLI-Teacher-Guide": "teacher guide for the CLI: the same jobs with gh teacher, step by step",
    "Staff-TAs-and-Multiple-Teachers": "TAs, co-teachers, roles and who can do what",
    "Course-Lifecycle-and-End-of-Term": "hide, release, lock and close; due dates; end of term, reuse, teardown",
    "Autograding-Basics": "how grading works: declarative tests, modes, results",
    "Autograder-Recipes": "ready-made setups per language (Python, Java/Gradle, C#, C/C++, Rust)",
    "Advanced-Autograding": "custom autograders, runtime, submission modes and tags, bundles, regrade",
    "Managing-Actions-Cost": "GitHub Actions minutes: what uses them and how to reduce them",
    "Web-Student-Guide": "student guide for the web app",
    "CLI-Student-Guide": "student guide for the CLI (gh student)",
    "gh-teacher": "reference: every gh teacher command, flag and scope",
    "gh-student": "reference: every gh student command and flag",
    "Installation": "install, upgrade and pin the gh extensions; login",
    "Assignment-Templates": "template repositories, repo shapes, starter code",
    "GitHub-Integration": "GitHub objects, permissions and token scopes in detail",
    "Known-Limitations": "what is not possible today, trust and security notes",
    "FAQ": "short answers to common questions",
    "Troubleshooting": "symptom, cause, fix tables",
    "Glossary": "terms and definitions",
    "Teacher-Guide": "stub page: points to the web and CLI teacher guides",
    "Autograders": "stub page: points to the autograding pages",
    "_Sidebar": "wiki navigation tree",
}


def slugify(title: str) -> str:
    """GitHub-style heading anchor: lowercase, punctuation dropped, spaces to hyphens."""
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", title)
    t = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", t)
    # text inside code spans stays as written (`<name>` is code, not an HTML tag); then real HTML tags go
    t = re.sub(r"`([^`]*)`", lambda m: m.group(1).replace("<", "\x00").replace(">", "\x01"), t)
    t = re.sub(r"<[^>]+>", "", t)
    t = t.replace("`", "").replace("*", "").strip().lower()
    out = []
    for ch in t:
        if ch in "-_" or unicodedata.category(ch)[0] in "LMN":
            out.append(ch)
        elif ch.isspace():
            out.append("-")
    return "".join(out)


HEADING = re.compile(r"^(#{1,6})[ \t]+(.*?)(?:[ \t]+#+)?[ \t]*$")
OPEN_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")


def parse_headings(text: str):
    """Return [(line, level, title, slug, end_line)] for headings outside code fences."""
    lines = text.splitlines()
    found, fence = [], None
    for no, raw in enumerate(lines, 1):
        if fence:
            st = raw.strip()
            if st and set(st) == {fence[0]} and len(st) >= fence[1]:
                fence = None
            continue
        m = OPEN_FENCE.match(raw)
        if m:
            fence = (m.group(1)[0], len(m.group(1)))
            continue
        h = HEADING.match(raw)
        if h and h.group(2):
            found.append((no, len(h.group(1)), h.group(2)))
    seen, out = {}, []
    for no, level, title in found:
        base = slugify(title)
        n = seen.get(base, 0)
        seen[base] = n + 1
        out.append([no, level, title, base if n == 0 else "%s-%d" % (base, n), len(lines)])
    for i, h in enumerate(out):
        for nxt in out[i + 1:]:
            if nxt[1] <= h[1]:
                h[4] = nxt[0] - 1
                break
    return [tuple(h) for h in out]


def load_pages(wiki: Path) -> dict:
    return {p.stem: p.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
            for p in sorted(wiki.glob("*.md")) if p.name not in NOT_PAGES}


def gist(text: str) -> str:
    for ln in text.splitlines():
        s = ln.strip()
        if not s or s[0] in "#|>-*<`!" or s.startswith("---"):
            continue
        s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s).replace("`", "").replace("*", "")
        return s if len(s) <= 120 else s[:117] + "..."
    return ""


def snapshot_commit() -> str:
    try:
        sys.path.insert(0, str(HERE))
        import check_latest
        return check_latest.SNAPSHOT["wiki_commit"]
    except Exception:
        return "unknown"


def build(wiki: Path) -> str:
    pages = load_pages(wiki)
    names = [n for n in PAGE_ORDER if n in pages] + sorted(n for n in pages if n not in PAGE_ORDER)
    commit = snapshot_commit()[:7]
    o = ["# Wiki index", "",
         "Generated by `scripts/build_index.py` from `references/official-wiki/` (wiki commit `%s`). Do not edit by hand." % commit,
         "",
         "Do not read this file whole. Search it, then read only the range you need:",
         "",
         "```bash",
         'grep -n -i "term" references/wiki-index.md',
         "sed -n 'START,ENDp' references/official-wiki/<Page>.md",
         "```",
         "",
         "Cite a section as `Page#anchor` (link form `https://github.com/foundation50/classroom50/wiki/Page#anchor`).",
         "Anchors follow GitHub's rule: lowercase, punctuation dropped, spaces to hyphens, repeated titles get -1, -2.",
         "", "## Pages", "", "| Page | Lines | Read it for |", "| --- | --- | --- |"]
    for n in names:
        o.append("| %s | %d | %s |" % (n, len(pages[n].splitlines()), HINTS.get(n) or gist(pages[n])))
    o += ["", "## Headings", "", "Format: `Page#anchor` L<first>-<last> then the heading with its level."]
    for n in names:
        heads = parse_headings(pages[n])
        o += ["", "### %s.md (%d lines)" % (n, len(pages[n].splitlines())), ""]
        for no, level, title, slug, end in heads:
            if level <= 4:
                o.append("`%s#%s` L%d-%d %s %s" % (n, slug, no, end, "#" * level, title))
    return "\n".join(o) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--wiki", default=str(ROOT / "references" / "official-wiki"))
    ap.add_argument("--out", default=str(ROOT / "references" / "wiki-index.md"))
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    text = build(Path(args.wiki))
    out = Path(args.out)
    if args.check:
        same = out.exists() and out.read_text(encoding="utf-8") == text
        print("wiki-index.md is up to date" if same else "wiki-index.md is STALE: run scripts/build_index.py")
        return 0 if same else 1
    out.write_text(text, encoding="utf-8")
    print("wrote %s (%d bytes, %d lines)" % (out, len(text.encode("utf-8")), text.count("\n")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
