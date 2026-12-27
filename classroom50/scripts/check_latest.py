#!/usr/bin/env python3
"""Compare this skill's bundled Classroom 50 snapshot with what is current upstream.

Checks (standard library only, short timeouts, never crashes on network errors):
  1. the live wiki (github.com/foundation50/classroom50/wiki): HEAD commit versus the bundled commit
  2. the newest gh-teacher and gh-student release tags, and the newest web app tag, versus the snapshot
No GitHub API is used (anonymous calls are rate limited): everything goes through git or plain HTTPS.

Usage:   python3 check_latest.py [--json] [--timeout SECONDS]
Exit:    0 current | 10 newer wiki or newer release exists | 20 nothing reachable | 21 only partly checked
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

# ---- snapshot bundled in this skill (update together with references/official-wiki) ----
SNAPSHOT = {
    "wiki_commit": "9887f6220e4a70ca2f0be96bf728569dbc9d5315",
    "wiki_commit_date": "2026-12-10",
    "wiki_synced_from": "foundation50/classroom50@d81c8ba",
    "cli_version": "1.60.1",
    "web_version": "1.60.1",
    "verified_on": "2026-12-21",
}
REPOS = {
    "wiki": "https://github.com/foundation50/classroom50.wiki.git",
    "teacher": "https://github.com/foundation50/gh-teacher.git",
    "student": "https://github.com/foundation50/gh-student.git",
    "main": "https://github.com/foundation50/classroom50.git",
}
RAW = "https://raw.githubusercontent.com/wiki/foundation50/classroom50/{page}.md"
RELEASE_PAGE = {
    "teacher": "https://github.com/foundation50/gh-teacher/releases/tag/v{v}",
    "student": "https://github.com/foundation50/gh-student/releases/tag/v{v}",
    "web": "https://github.com/foundation50/classroom50/releases/tag/web-v{v}",
}
UA = "classroom50-skill-check/1.0"
BUNDLED = Path(__file__).resolve().parent.parent / "references" / "official-wiki"


def parse_advertisement(data: bytes) -> dict:
    """Parse a git smart-HTTP ref advertisement (protocol v0) into {ref: sha}."""
    refs, i = {}, 0
    while i + 4 <= len(data):
        try:
            n = int(data[i:i + 4], 16)
        except ValueError:
            break
        if n == 0:
            i += 4
            continue
        text = data[i + 4:i + n].split(b"\0", 1)[0].decode("ascii", "replace").strip()
        i += n
        m = re.match(r"([0-9a-f]{40}) (\S+)$", text)
        if m and not m.group(2).endswith("^{}"):
            refs[m.group(2)] = m.group(1)
    return refs


def list_refs(url: str, timeout: int, patterns: list):
    """Return ({ref: sha}, how) using git ls-remote, else the smart-HTTP advertisement; (None, None) if unreachable."""
    if shutil.which("git"):
        env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
        try:
            out = subprocess.run(["git", "ls-remote", url, *patterns], capture_output=True, text=True,
                                 encoding="utf-8", errors="replace", timeout=timeout, env=env, check=True).stdout
            refs = {}
            for line in out.splitlines():
                sha, _, ref = line.partition("\t")
                if ref and not ref.endswith("^{}"):
                    refs[ref] = sha
            if refs:
                return refs, "git"
        except Exception:
            pass
    try:
        req = urllib.request.Request(url + "/info/refs?service=git-upload-pack", headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 (fixed https URLs)
            refs = parse_advertisement(resp.read())
        if refs:
            return refs, "https"
    except Exception:
        pass
    return None, None


def vt(version: str):
    m = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", version)
    return tuple(int(x) for x in m.groups()) if m else None


def latest_tag(refs, prefix: str):
    best = None
    for ref in refs or {}:
        if ref.startswith("refs/tags/" + prefix):
            v = ref[len("refs/tags/" + prefix):]
            if vt(v) and (best is None or vt(v) > vt(best)):
                best = v
    return best


def raw_compare(timeout: int):
    """Fallback when no ref list is reachable: compare raw pages with the bundled copies."""
    names = sorted(p.stem for p in BUNDLED.glob("*.md") if p.name != "MIRROR-README.md")

    def one(name):
        try:
            req = urllib.request.Request(RAW.format(page=name), headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310
                live = resp.read().replace(b"\r\n", b"\n")
            local = (BUNDLED / (name + ".md")).read_bytes().replace(b"\r\n", b"\n")
            return name, "same" if live == local else "changed"
        except Exception:
            return name, "failed"

    with ThreadPoolExecutor(max_workers=8) as ex:
        res = list(ex.map(one, names))
    return ([n for n, s in res if s == "same"], [n for n, s in res if s == "changed"],
            [n for n, s in res if s == "failed"])


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    ap.add_argument("--timeout", type=int, default=25, help="seconds per network call (default 25)")
    args = ap.parse_args()

    jobs = {"wiki": ["HEAD"], "teacher": ["refs/tags/v*"], "student": ["refs/tags/v*"],
            "main": ["HEAD", "refs/tags/web-v*"]}
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = {k: ex.submit(list_refs, REPOS[k], args.timeout, pats) for k, pats in jobs.items()}
        got = {k: f.result() for k, f in futs.items()}

    wiki_refs, wiki_via = got["wiki"]
    wiki_head = (wiki_refs or {}).get("HEAD")
    raw = None if wiki_head else raw_compare(args.timeout)
    raw_ok = bool(raw and (raw[0] or raw[1]))
    wiki_reached = wiki_head is not None or raw_ok
    wiki_moved = (wiki_head is not None and wiki_head != SNAPSHOT["wiki_commit"]) or bool(raw and raw[1])

    latest = {"teacher": latest_tag(got["teacher"][0], "v"), "student": latest_tag(got["student"][0], "v"),
              "web": latest_tag(got["main"][0], "web-v")}
    snap = {"teacher": SNAPSHOT["cli_version"], "student": SNAPSHOT["cli_version"], "web": SNAPSHOT["web_version"]}
    newer = {k: v for k, v in latest.items() if v and vt(v) > vt(snap[k])}
    releases_complete = all(latest.values())
    reached_any = wiki_reached or any(latest.values())

    if not reached_any:
        code = 20
    elif wiki_moved or newer:
        code = 10
    else:
        code = 0 if (wiki_reached and releases_complete) else 21

    if args.json:
        print(json.dumps({
            "snapshot": SNAPSHOT,
            "wiki": {"head": wiki_head, "via": wiki_via, "moved": wiki_moved, "reached": wiki_reached,
                     "raw_changed": raw[1] if raw else None},
            "latest": latest, "newer": newer, "exit": code}, indent=2))
        return code

    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")  # consoles that cannot print every character
    s = SNAPSHOT
    verdict = f"VERDICT (exit {code}):"
    fetch = f'"{sys.executable}" "{Path(__file__).resolve().with_name("fetch_wiki.py")}"'
    print(f"Bundled snapshot : wiki {s['wiki_commit'][:7]} ({s['wiki_commit_date']}, synced from "
          f"{s['wiki_synced_from']}), CLI {s['cli_version']}, web app {s['web_version']}")
    if wiki_head:
        state = "MOVED ON since the bundled wiki" if wiki_moved else "same as the bundled wiki"
        print(f"Live wiki HEAD   : {wiki_head[:7]} via {wiki_via} -> {state}")
    elif raw_ok:
        tail = "MOVED ON" if raw[1] else "same as the bundled wiki (commit not verified)"
        print(f"Live wiki (raw)  : {len(raw[0])} pages identical, {len(raw[1])} changed "
              f"({', '.join(raw[1][:8]) or '-'}), {len(raw[2])} not fetched -> {tail}")
    else:
        print("Live wiki        : NOT REACHABLE")
    for key, label in (("teacher", "gh-teacher"), ("student", "gh-student"), ("web", "web app")):
        v = latest[key]
        if v is None:
            print(f"{label:<17}: NOT REACHABLE (no tags read)")
        elif key in newer:
            print(f"{label:<17}: {v} -> NEWER than the snapshot ({snap[key]}): {RELEASE_PAGE[key].format(v=v)}")
        else:
            print(f"{label:<17}: {v} -> same as the snapshot")
    print()
    if not reached_any:
        print(f"{verdict} could not reach GitHub. Answer from the bundled snapshot, say it may be outdated, and ask the")
        print("         user to paste the wiki page or the `gh teacher --help` output if the answer is version-sensitive.")
    elif wiki_moved:
        print(f"{verdict} the live wiki is ahead of the bundled copy.")
        print(f"  -> run: {fetch} --diff --show")
        print("     (changed pages), answer from the fresh text,")
        print("     and tell the user which statements come from the live wiki and which from the snapshot.")
        if newer:
            print("  -> a newer release also exists: open the release page(s) above before answering about new flags.")
    elif newer:
        print(f"{verdict} a newer release exists but the wiki is unchanged. The bundled wiki is still the latest")
        print("         documentation; say that the release may add or change behaviour and open the release page(s)")
        print("         above before answering about new flags or screens.")
    elif code == 0:
        print(f"{verdict} the bundled snapshot is current for this check; the bundled wiki pages can be trusted.")
    elif wiki_reached:
        print(f"{verdict} the wiki matches, but the latest CLI/web releases could NOT all be checked, so a newer release")
        print("         may exist. Say so, or ask the user for `gh extension list` output.")
    else:
        print(f"{verdict} no newer release found, but the live wiki could NOT be checked, so pages may be newer than the")
        print("         bundled copy. Prefer a live page when you can fetch one, and say which source you used.")
    return code


if __name__ == "__main__":
    sys.exit(main())
