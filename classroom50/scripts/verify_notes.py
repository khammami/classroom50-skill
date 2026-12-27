#!/usr/bin/env python3
"""Check this skill's hand-written notes against the bundled wiki mirror.

  ERROR  a `Page#anchor` citation whose heading does not exist in references/official-wiki
  ERROR  a references/..., scripts/... or assets/... path that does not exist in this skill
  WARN   a citation naming no wiki page, a --flag, or a `gh teacher|student <command>` path
         that appears in no wiki page (an invented name is the usual cause)
  INFO   (--bold) a **bold label** found in no wiki page (UI labels must come from the wiki)
Run it after refreshing the mirror: the notes it flags are the ones to re-read.

Usage:   python3 verify_notes.py [FILE ...] [--bold] [--quiet] [--selftest]
Default files: SKILL.md and references/*.md (not wiki-index.md).
  --selftest  check the wiki's own #anchor links against the slug rule instead
Exit:    0 no errors (warnings may remain) | 1 errors found
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from build_index import load_pages, parse_headings  # noqa: E402

CITE = re.compile(r"(?<![A-Za-z0-9_-])([A-Za-z][A-Za-z0-9_-]*)(?:\.md)?#([A-Za-z0-9][A-Za-z0-9_-]*)")
FLAG = re.compile(r"(?<![\w-])(--[a-z][a-z0-9]*(?:-[a-z0-9]+)*)")
CMD = re.compile(r"\bgh (teacher|student)((?: [a-z][a-z0-9-]*){0,4})")
FILEREF = re.compile(r"\b((?:references|scripts|assets)/[A-Za-z0-9_./-]*[A-Za-z0-9_])")
BOLD = re.compile(r"\*\*([^*\n]{2,80})\*\*")


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*")
    ap.add_argument("--bold", action="store_true")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()

    pages = load_pages(ROOT / "references" / "official-wiki")
    anchors = {n: {h[3] for h in parse_headings(t)} for n, t in pages.items()}
    lower = {n.lower(): n for n in pages}

    if args.selftest:
        bad = total = 0
        for n, t in pages.items():
            for m in re.finditer(r"\]\(([A-Za-z0-9_-]*)#([^)\s]+)\)", t):
                total += 1
                target = lower.get((m.group(1) or n).lower())
                if target is None or m.group(2) not in anchors[target]:
                    bad += 1
                    print("  %s: link (%s#%s) does not resolve" % (n, m.group(1) or "", m.group(2)))
        print("self-test: %d anchor links in the wiki, %d unresolved" % (total, bad))
        return 0 if bad == 0 else 1

    corpus = "\n".join(pages.values())
    corpus_low = re.sub(r"\s+", " ", corpus).lower()
    wiki_flags = set(FLAG.findall(corpus))
    own_flags = {"--branch", "--depth"}  # git clone, in the offline grader section
    for s in (ROOT / "scripts").glob("*.py"):
        own_flags |= set(FLAG.findall(s.read_text(encoding="utf-8", errors="replace")))
    wiki_cmds = {(m.group(1),) + tuple(m.group(2).split()) for m in CMD.finditer(corpus)}

    if args.files:
        files = [Path(f) for f in args.files]
    else:
        files = [ROOT / "SKILL.md"] + sorted((ROOT / "references").glob("*.md"))
        files = [f for f in files if f.exists() and f.name != "wiki-index.md"]

    total_err = total_warn = 0
    for f in files:
        text = f.read_text(encoding="utf-8", errors="replace")
        errs, warns, infos = [], [], []
        cites = sorted(set(CITE.findall(text)))
        for page, anchor in cites:
            target = lower.get(page.lower())
            if target is None:
                warns.append("%s#%s: no wiki page named %s" % (page, anchor, page))
            elif anchor not in anchors[target]:
                errs.append("%s#%s: no such heading anchor in %s.md" % (page, anchor, target))
        refs = sorted(set(FILEREF.findall(text)))
        for ref in refs:
            if not (ROOT / ref).exists():
                errs.append("%s: path does not exist in this skill" % ref)
        flags = sorted(set(FLAG.findall(text)) - own_flags)
        for fl in flags:
            if fl not in wiki_flags:
                warns.append("%s: flag appears in no wiki page" % fl)
        cmds = sorted({(m.group(1),) + tuple(m.group(2).split()) for m in CMD.finditer(text)})
        for c in cmds:
            k = min(len(c) - 1, 2)
            if not any(w[0] == c[0] and w[1:1 + k] == c[1:1 + k] for w in wiki_cmds):
                warns.append("gh %s: command path not found in the wiki" % " ".join(c))
        if args.bold:
            for label in sorted(set(BOLD.findall(text))):
                norm = re.sub(r"\s+", " ", label).strip(" :.").lower()
                if "/" not in norm and norm and norm not in corpus_low:
                    infos.append("**%s**: not found in the wiki text" % label)
        total_err += len(errs)
        total_warn += len(warns)
        print("%s: %d citations, %d paths, %d flags, %d commands -> %d errors, %d warnings"
              % (f.name, len(cites), len(refs), len(flags), len(cmds), len(errs), len(warns)))
        if not args.quiet or errs or warns:
            for tag, items in (("ERROR", errs), ("WARN ", warns), ("INFO ", infos)):
                for it in items[:60]:
                    print("  %s %s" % (tag, it))
                if len(items) > 60:
                    print("  %s ... %d more" % (tag, len(items) - 60))
    print("Result: %d errors, %d warnings in %d files" % (total_err, total_warn, len(files)))
    return 1 if total_err else 0


if __name__ == "__main__":
    try:
        import signal
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)  # exit quietly when piped to head
    except Exception:
        pass  # no SIGPIPE on Windows
    sys.exit(main())
