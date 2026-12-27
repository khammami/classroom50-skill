#!/usr/bin/env python3
"""Behaviour checks for the Classroom 50 skill against the released product (standard library only).

  cli        every `gh teacher` / `gh student` command and flag in the notes exists in the real CLIs
  validator  scripts/lint_tests.py gives the same verdict as the CLI's own validation of a tests file
  runner     what the notes say about grading, run through the real grading runner
  labels     bold UI labels in the web notes exist in the web app's English strings

Setup (a maintainer step; the skill itself needs none of this). See README.md next to this file.

  git clone --depth 1 --branch web-v<VERSION> https://github.com/foundation50/classroom50
  gh extension install foundation50/gh-teacher && gh extension install foundation50/gh-student
  python3 tests/behaviour/run.py --upstream classroom50

The runner suite executes the shell commands written in this file (printf, test, sleep, pytest) on this
machine. A suite whose inputs are missing is reported as skipped. Exit status: 1 if anything failed.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SKILL = REPO / "classroom50"
NOTES = [SKILL / "SKILL.md"] + sorted(p for p in (SKILL / "references").glob("*.md") if p.name != "wiki-index.md")
WEB_NOTES = ("teacher-web.md", "student.md")

# `--flags` the notes may mention that belong to other tools.
EXTERNAL_FLAGS = {
    "--pin", "--all",                                   # gh extension
    "--repo",                                           # gh workflow run, gh attestation verify
    "--jq", "--paginate",                               # gh api
    "--ff-only", "--force", "--no-verify", "--branch", "--depth",   # git
    "--console", "--nologo",                            # gradle, dotnet
    "--token",                                          # the notes say no such flag exists (checked below)
    "--diff", "--show", "--grep", "--page", "--list", "--bundled", "--lines", "--check", "--bold",
    "--selftest", "--quiet", "--dir", "--json",         # this skill's scripts (--json is also a CLI flag)
}
# Bold text in the web notes that is not a string of the web app (GitHub's own screens, or prose).
NOT_APP_STRINGS = {
    "members: read",                                    # GitHub fine-grained token permission
    "github organization invitation by email",          # GitHub's own email
    "fast-forward, never a force push",                 # prose
}

results: list[tuple[str, str, bool, str]] = []
skipped: list[tuple[str, str]] = []


def check(suite: str, name: str, ok: bool, detail: str = "") -> None:
    results.append((suite, name, bool(ok), detail))


def run(cmd, env=None, timeout=120, cwd=None):
    return subprocess.run(cmd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=timeout, cwd=cwd, stdin=subprocess.DEVNULL)


def offline_env(tmp: str) -> dict:
    """Point the CLIs at a host that does not exist, with a dummy token: nothing reaches GitHub."""
    env = dict(os.environ)
    env.update(GH_HOST="github.invalid", GH_TOKEN="dummy", GH_CONFIG_DIR=tmp, NO_COLOR="1",
               GH_NO_UPDATE_NOTIFIER="1", GH_NO_EXTENSION_UPDATE_NOTIFIER="1")
    env.pop("GITHUB_TOKEN", None)
    return env


# ---------------------------------------------------------------- cli
def command_tree(cli: list, env: dict) -> dict:
    tree: dict = {}

    def walk(path: tuple) -> None:
        r = run(cli + list(path) + ["--help"], env=env)
        subs, flags, shorts, section = set(), set(), set(), None
        for line in (r.stdout + r.stderr).splitlines():
            if re.match(r"(Available|Additional) Commands:", line):
                section = "cmd"
            elif re.match(r"(Global )?Flags:", line):
                section = "flag"
            elif line and not line[0].isspace():
                section = None
            elif section == "cmd":
                m = re.match(r"\s+([a-z][a-z0-9-]*)\s", line)
                if m and m.group(1) != "help":
                    subs.add(m.group(1))
            elif section == "flag":
                m = re.match(r" {1,8}(?:(-\w), )?(--[a-z][a-z0-9-]*)", line)
                if m:
                    flags.add(m.group(2))
                    shorts.update([m.group(1)] if m.group(1) else [])
        tree[path] = (subs, flags, shorts)
        for sub in sorted(subs):
            walk(path + (sub,))

    walk(())
    return tree


def snippets(text: str):
    """Fenced code lines (with continuations joined) and inline code spans."""
    fence, buf = False, ""
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fence, buf = not fence, ""
        elif fence:
            if line.rstrip().endswith("\\"):
                buf += line.rstrip()[:-1] + " "
            else:
                yield buf + line
                buf = ""
        else:
            yield from re.findall(r"`([^`]+)`", line)


def check_invocation(where: str, kind: str, rest: str, tree: dict) -> None:
    rest = re.split(r" (?:&&|\|\||;|\|) |\s#|;\s", rest)[0]
    tokens = rest.split()
    path, paths, i = (), None, 0
    while i < len(tokens):
        word = tokens[i].strip(".,:;()[]'\"")
        alts = word.split("|")
        if not (word and all(a in tree[path][0] for a in alts)):
            break
        i += 1
        if len(alts) > 1:
            paths = [path + (a,) for a in alts]
            break
        path += (word,)
    paths = paths or [path]
    label = "%s: gh %s %s" % (where, kind, " ".join(tokens)[:60])
    subs = tree[paths[0]][0]
    if subs and i < len(tokens) and re.fullmatch(r"[a-z][a-z0-9-]+", tokens[i].strip(".,:;")):
        check("cli", label, False, "unknown subcommand %r" % tokens[i])
        return
    bad = []
    for tok in tokens[i:]:
        tok = tok.strip("[](),.:;'\"")
        if re.fullmatch(r"--[a-z][a-z0-9-]*(=.*)?", tok):
            bad += [tok for p in paths if tok.split("=")[0] not in tree[p][1] | {"--help"}]
        elif re.fullmatch(r"-[A-Za-z]", tok):
            bad += [tok for p in paths if tok not in tree[p][2] | {"-h"}]
    check("cli", label, not bad, "flag(s) not accepted by this command: %s" % ", ".join(sorted(set(bad))))


def suite_cli(clis: dict, env: dict) -> None:
    trees = {kind: command_tree(cli, env) for kind, cli in clis.items()}
    every_flag = {f for t in trees.values() for _, flags, _ in t.values() for f in flags}
    check("cli", "there is no --token flag, as teacher-cli.md says", "--token" not in every_flag)
    for f in NOTES:
        text = f.read_text(encoding="utf-8")
        for snip in snippets(text):
            for m in re.finditer(r"\bgh (teacher|student)\b(.*?)(?=\bgh (?:teacher|student)\b|$)", snip):
                if m.group(1) in trees:
                    check_invocation(f.name, m.group(1), m.group(2), trees[m.group(1)])
        unknown = sorted(set(re.findall(r"(?<![\w-])--[a-z][a-z0-9]*(?:-[a-z0-9]+)*", text))
                         - every_flag - EXTERNAL_FLAGS)
        check("cli", "%s: every --flag exists somewhere" % f.name, not unknown, ", ".join(unknown))


# ---------------------------------------------------------------- validator
T = {"name": "a", "type": "run", "run": "true"}
IO = {"name": "a", "type": "io", "run": "true", "comparison": "included", "expected": "x"}
V1 = "classroom50/tests/v1"


def cases():
    yield "minimal run test", [T]
    yield "io test", [IO]
    yield "python test", [dict(T, type="python")]
    yield "envelope with defaults", {"schema": V1, "tests": [T], "defaults": {"failure-details": "none"}}
    yield "exact without expected", [{"name": "a", "type": "io", "run": "true", "comparison": "exact"}]
    yield "name of 100 bytes", [dict(T, name="é" * 50)]
    yield "name of 101 bytes", [dict(T, name="é" * 50 + "x")]
    yield "empty name", [dict(T, name="")]
    yield "control character in name", [dict(T, name="a\tb")]
    yield "no run", [{"name": "a", "type": "run"}]
    yield "empty run", [dict(T, run="")]
    yield "unknown type", [dict(T, type="make")]
    yield "duplicate names", [T, T]
    yield "100 tests", [dict(T, name=str(i)) for i in range(100)]
    yield "101 tests", [dict(T, name=str(i)) for i in range(101)]
    for v in (0, 1, 600, 601, -1, 1.5, None):
        yield "timeout %r" % v, [dict(T, timeout=v)]
    for v in (0, 1000, 1001, -1, True, "1"):
        yield "points %r" % v, [dict(T, points=v)]
    yield "points written 1e3", b'[{"name":"a","type":"run","run":"true","points":1e3}]'
    for v in (0, 255, 256, -1):
        yield "exit-code %r" % v, [dict(T, **{"exit-code": v})]
    yield "exit-code on io", [dict(IO, **{"exit-code": 0})]
    yield "exit-code on python", [dict(T, type="python", **{"exit-code": 0})]
    yield "io without comparison", [{"name": "a", "type": "io", "run": "true", "expected": "x"}]
    yield "unknown comparison", [dict(IO, comparison="equals")]
    yield "included with empty expected", [dict(IO, expected="")]
    yield "input and input-file", [dict(IO, input="1", **{"input-file": "f"})]
    yield "expected and expected-file", [dict(IO, **{"expected-file": "f"})]
    yield "empty input beside input-file", [dict(IO, input="", **{"input-file": "f"})]
    yield "expected on a run test", [dict(T, expected="x")]
    yield "empty comparison on a run test", [dict(T, comparison="")]
    yield "unknown key", [dict(T, weight=1)]
    yield "failure-details value", [dict(T, **{"failure-details": "some"})]
    yield "empty failure-details", [dict(T, **{"failure-details": ""})]
    yield "show-output as text", [dict(T, **{"show-output": "yes"})]
    yield "empty list", []
    yield "envelope, wrong schema", {"schema": "v2", "tests": [T]}
    yield "envelope without tests", {"schema": V1}
    yield "envelope, extra key", {"schema": V1, "tests": [T], "note": "x"}
    yield "defaults, unknown key", {"schema": V1, "tests": [T], "defaults": {"points": 1}}
    yield "top level is a string", "x"
    yield "not JSON", b"[{]"
    yield "data after the array", b"[] []"
    yield "UTF-8 with BOM", b"\xef\xbb\xbf" + json.dumps([T]).encode()
    yield "UTF-16", json.dumps([T]).encode("utf-16")


# Cases where the linter is stricter than the CLI on purpose.
STRICTER = {"capitalised keys": [{"Name": "a", "Type": "run", "Run": "true"}]}


def suite_validator(teacher: list, env: dict, tmp: str) -> None:
    path = Path(tmp) / "tests.json"
    for name, doc in list(cases()) + list(STRICTER.items()):
        path.write_bytes(doc if isinstance(doc, bytes) else json.dumps(doc).encode())
        r = run(teacher + ["assignment", "add", "zz-org", "zz-class", "zz-slug", "--name", "x", "--tests",
                           str(path)], env=env)
        out = r.stdout + r.stderr
        cli = "accept" if "not signed in" in out else "reject" if "--tests" in out else "?"
        lint = run([sys.executable, str(SKILL / "scripts" / "lint_tests.py"), str(path)])
        verdict = "accept" if lint.returncode == 0 else "reject"
        ok = (cli, verdict) == ("accept", "reject") if name in STRICTER else cli == verdict
        check("validator", name, ok, "CLI %s, lint_tests %s | %s" % (cli, verdict, out.strip()[-160:]))


# ---------------------------------------------------------------- runner
def grade(grade_local: Path, tmp: str, tests: list, files: dict | None = None,
          fixtures: dict | None = None, defaults: dict | None = None):
    root = Path(tempfile.mkdtemp(dir=tmp))
    for folder, content in (("co", files or {}), ("fx", fixtures or {})):
        (root / folder).mkdir()
        for name, body in content.items():
            (root / folder / name).write_text(body, encoding="utf-8")
    doc = {"schema": V1, "tests": tests, **({"defaults": defaults} if defaults else {})}
    (root / "tests.json").write_text(json.dumps(doc), encoding="utf-8")
    env = dict(os.environ, PATH=os.path.dirname(sys.executable) + os.pathsep + os.environ.get("PATH", ""))
    r = run([sys.executable, "-I", str(grade_local), str(root / "tests.json"), str(root / "fx"),
             str(root / "co")], env=env, timeout=300)
    if r.returncode:
        return {}, r.stderr, "error"
    data = json.loads((root / "co" / "result.json").read_text(encoding="utf-8"))
    body = (root / "co" / "release-body.md").read_text(encoding="utf-8")
    status = re.search(r"^status=(\S+)", r.stdout, re.M)
    return {t["test-name"]: t for t in data["tests"]}, body, status.group(1) if status else "?"


def suite_runner(upstream: Path, tmp: str) -> None:
    gl = upstream / "examples" / "declarative-tests" / "grade-local.py"

    def io(name, run_cmd, expected, mode, **kw):
        return dict({"name": name, "type": "io", "run": run_cmd, "expected": expected, "comparison": mode,
                     "points": 1}, **kw)

    def sh(name, run_cmd, **kw):
        return dict({"name": name, "type": "run", "run": run_cmd, "points": 1}, **kw)

    def expect(res, name, passed, claim):
        got = res.get(name, {}).get("passed")
        check("runner", claim, got is passed, "test %r passed=%r, expected %r" % (name, got, passed))

    res, _, _ = grade(gl, tmp, [
        io("exact-trim", r"printf '  42 \n\n'", "42", "exact"),
        io("exact-inner", "echo 4 2", "42", "exact"),
        io("included", "echo answer is 42 ok", "is 42", "included"),
        io("stderr", "echo oops >&2", "oops", "included"),
        io("regex-lines", r"printf 'a\nb\nc\n'", "^b$", "regex"),
        io("regex-search", "echo xx42yy", "[0-9]+", "regex"),
        io("stdin", "cat", "hello", "exact", input="hello"),
        dict({"name": "files", "type": "io", "run": "cat", "comparison": "exact", "points": 1},
             **{"input-file": "in.txt", "expected-file": "out.txt"}),
    ], fixtures={"in.txt": "7\n", "out.txt": "7\n"})
    expect(res, "exact-trim", True, "exact ignores leading and trailing whitespace")
    expect(res, "exact-inner", False, "exact does not ignore inner whitespace")
    expect(res, "included", True, "included is a substring match")
    expect(res, "stderr", False, "io compares stdout only")
    expect(res, "regex-lines", True, "regex is multiline")
    expect(res, "regex-search", True, "regex is a search, not a full match")
    expect(res, "stdin", True, "input is fed to stdin")
    expect(res, "files", True, "input-file and expected-file are read from the bundle")

    res, body, status = grade(gl, tmp, [
        sh("zero", "true"),
        sh("nonzero", "exit 1"),
        sh("wanted", "exit 3", **{"exit-code": 3}),
        sh("merged", "echo one; echo two >&2; echo three; exit 1"),
        sh("setup-fails", "true", setup="false"),
        sh("state", 'test -z "$X" && test -f marker', setup="mkdir -p sub && cd sub && export X=1"),
        sh("make-file", "echo 1 > made.txt"),
        sh("see-file", "test -f made.txt"),
        sh("bundle", 'test -f "$CLASSROOM50_BUNDLE_DIR/hidden.txt" && test ! -f hidden.txt'),
    ], files={"marker": ""}, fixtures={"hidden.txt": "x"})
    expect(res, "zero", True, "exit-code defaults to 0")
    expect(res, "nonzero", False, "a non-zero exit fails a run test")
    expect(res, "wanted", True, "exit-code sets the expected code")
    check("runner", "run tests merge stdout and stderr in arrival order",
          re.search(r"one\s+two\s+three", body) is not None, body[-300:])
    expect(res, "setup-fails", False, "a failing setup fails the test")
    expect(res, "state", True, "cd and export do not persist; commands start in the checkout")
    expect(res, "see-file", True, "files persist between tests")
    expect(res, "bundle", True, "CLASSROOM50_BUNDLE_DIR points at the bundle, outside the checkout")

    res, body, _ = grade(gl, tmp, [
        sh("explicit", "sleep 3", timeout=1),
        sh("default", "sleep 11"),
        sh("separate", "sleep 2", setup="sleep 2", timeout=3),
    ])
    expect(res, "explicit", False, "timeout is enforced")
    check("runner", "an omitted timeout means 10 s", "timed out after 10s" in body, body[-200:])
    expect(res, "separate", True, "timeout applies to setup and run separately")

    _, _, status = grade(gl, tmp, [sh("ok", "true"), sh("info", "false", points=0)])
    check("runner", "a failing 0-point test still sets status failure", status == "failure", status)
    _, _, status = grade(gl, tmp, [sh("ok", "true")])
    check("runner", "all passing sets status success", status == "success", status)

    def fail_body(level):
        return grade(gl, tmp, [io("t", "echo ACTUALOUT", "WANTEDOUT", "exact", **{"failure-details": level})])[1]

    full, actual, none = fail_body("full"), fail_body("actual-only"), fail_body("none")
    check("runner", "failure-details full shows expected and actual", "WANTEDOUT" in full and "ACTUALOUT" in full)
    check("runner", "failure-details actual-only hides expected", "ACTUALOUT" in actual and "WANTEDOUT" not in actual)
    check("runner", "failure-details none hides both", "ACTUALOUT" not in none and "WANTEDOUT" not in none)
    _, body, _ = grade(gl, tmp, [sh("t", "echo SHOWNOUTPUT", **{"show-output": True})])
    check("runner", "show-output shows output of a passing test", "SHOWNOUTPUT" in body)
    _, body, _ = grade(gl, tmp, [sh("t", "false", **{"show-command": True}, setup="true # SETUPMARK")])
    check("runner", "show-command prints setup and run commands", "SETUPMARK" in body and "false" in body)
    _, body, _ = grade(gl, tmp, [io("t", "echo ACTUALOUT", "WANTEDOUT", "exact")],
                       defaults={"failure-details": "none"})
    check("runner", "envelope defaults apply to tests", "WANTEDOUT" not in body)
    _, body, _ = grade(gl, tmp, [sh("t", "printf 'y%.0s' $(seq 1 9000); exit 1")])
    check("runner", "release body clips output near 2,000 characters", 1500 < body.count("y") < 2600,
          "%d characters of output kept" % body.count("y"))

    for name, doc, message in (("a bare array is rejected by the runner", [T], "bare test array"),
                               ("a non-object is rejected by the runner", "x", "not a JSON object")):
        path = Path(tmp) / "shape.json"
        path.write_text(json.dumps(doc), encoding="utf-8")
        r = run([sys.executable, "-I", str(gl), str(path), tmp, tmp])
        check("runner", name, r.returncode == 1 and message in r.stderr, r.stderr[-200:])

    if run([sys.executable, "-c", "import pytest, pytest_jsonreport"]).returncode:
        skipped.append(("runner", "python test type (pip install pytest pytest-json-report)"))
        return
    res, _, _ = grade(gl, tmp, [{"name": "py", "type": "python", "run": "python3 -m pytest -q", "points": 4}],
                      files={"test_x.py": "def test_a():\n    assert 1\n\ndef test_b():\n    assert 0\n"})
    got = {k: (v["score"], v["max-score"]) for k, v in res.items()}
    check("runner", "python test type splits points across cases",
          sum(s for s, _ in got.values()) == 2 and sum(m for _, m in got.values()) == 4, str(got))


# ---------------------------------------------------------------- labels
def suite_labels(upstream: Path) -> None:
    strings: list[str] = []

    def walk(node):
        if isinstance(node, dict):
            for value in node.values():
                walk(value)
        elif isinstance(node, str):
            plain = re.sub(r"\{\{[^}]*\}\}", "n", re.sub(r"<[^>]+>", "", node))  # {{count}} is written N in the notes
            strings.append(re.sub(r"\s+", " ", plain).lower())

    walk(json.loads((upstream / "web" / "src" / "locales" / "en.json").read_text(encoding="utf-8")))
    blob = "\n".join(strings)
    for name in WEB_NOTES:
        text = (SKILL / "references" / name).read_text(encoding="utf-8")
        for label in sorted(set(re.findall(r"\*\*([^*\n]{2,80})\*\*", text))):
            want = re.sub(r"\s*\(N\)$", "", re.sub(r"\s+", " ", label)).strip(" .:…").lower()
            found = want in NOT_APP_STRINGS or re.search(r"(?<!\w)%s(?!\w)" % re.escape(want), blob)
            check("labels", "%s: %s" % (name, label), bool(found), "not found in the app's English strings")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--upstream", type=Path, help="checkout of foundation50/classroom50 at the release tag")
    ap.add_argument("--gh-teacher", help="gh-teacher binary (default: the `gh teacher` extension)")
    ap.add_argument("--gh-student", help="gh-student binary (default: the `gh student` extension)")
    ap.add_argument("-k", action="append", choices=("cli", "validator", "runner", "labels"), help="run one suite")
    ap.add_argument("-v", action="store_true", help="list passing checks too")
    args = ap.parse_args()
    want = set(args.k or ("cli", "validator", "runner", "labels"))

    with tempfile.TemporaryDirectory() as tmp:
        env = offline_env(tmp)
        clis = {}
        for kind, binary in (("teacher", args.gh_teacher), ("student", args.gh_student)):
            cli = [os.path.abspath(binary)] if binary else ["gh", kind]
            if shutil.which(cli[0]) and run(cli + ["--help"]).returncode == 0:
                clis[kind] = cli
            else:
                skipped.append(("cli", "gh %s is not installed" % kind))
        if "cli" in want and clis:
            suite_cli(clis, env)
        if "validator" in want:
            suite_validator(clis["teacher"], env, tmp) if "teacher" in clis else skipped.append(
                ("validator", "needs gh teacher"))
        for suite in ("runner", "labels"):
            if suite not in want:
                continue
            if not args.upstream or not args.upstream.is_dir():
                skipped.append((suite, "needs --upstream"))
            elif suite == "runner":
                suite_runner(args.upstream.resolve(), tmp)
            else:
                suite_labels(args.upstream.resolve())

    for suite in ("cli", "validator", "runner", "labels"):
        mine = [r for r in results if r[0] == suite]
        if mine:
            print("%-9s %3d passed, %d failed" % (suite, sum(r[2] for r in mine), sum(not r[2] for r in mine)))
        for _, name, ok, detail in mine:
            if not ok:
                print("  FAIL %s\n       %s" % (name, detail[:300]))
            elif args.v:
                print("  ok   %s" % name)
    for suite, why in skipped:
        print("skipped %s: %s" % (suite, why))
    return 1 if any(not r[2] for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
