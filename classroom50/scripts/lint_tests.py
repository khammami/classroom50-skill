#!/usr/bin/env python3
"""Lint a Classroom 50 declarative tests file against the published tests-v1 schema rules.

Accepts a bare JSON array of tests (what the CLI --tests flag takes) or the full envelope
{"schema": "classroom50/tests/v1", "tests": [...], "defaults": {...}}.
It does not run the tests: the grader does that in GitHub Actions (references/autograding.md shows how to
try them offline).

Usage:   python3 lint_tests.py FILE|-  [--quiet]
Exit:    0 no errors (warnings possible) | 1 errors | 2 unreadable or not JSON
Rules mirror schemas/tests-v1.schema.json of github.com/foundation50/classroom50 (checked against the
bundled snapshot), plus the two rules the schema cannot express: names are unique and at most 100 UTF-8 bytes.
Where the released CLI accepts something the schema would not (an optional field that is null or ""), this warns instead of failing.
"""
from __future__ import annotations

import argparse
import json
import re
import sys

TYPES = ("io", "run", "python")
COMPARISONS = ("included", "exact", "regex")
DETAILS = ("full", "actual-only", "none")
KEYS = {"name", "type", "setup", "run", "input", "input-file", "expected", "expected-file", "comparison",
        "timeout", "exit-code", "points", "failure-details", "show-output", "show-command"}
CONTROL = re.compile(r"[\x00-\x1f\x7f]")
# Optional fields the CLI reads as "not set" when they are null (and, for text fields, "").
TEXT_OPTIONAL = {"setup", "input", "input-file", "expected", "expected-file", "comparison", "failure-details"}
OPTIONAL = TEXT_OPTIONAL | {"timeout", "exit-code", "points", "show-output", "show-command"}


def is_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def drop_unset(obj, where, warnings):
    unset = sorted(k for k, v in obj.items() if k in OPTIONAL and (v is None or (v == "" and k in TEXT_OPTIONAL)))
    for k in unset:
        warnings.append("%s: %s is %s: the CLI treats it as not set, so leave the key out"
                        % (where, k, "null" if obj[k] is None else "empty"))
    return {k: v for k, v in obj.items() if k not in unset}


def lint_test(i, t, errors, warnings):
    where = "tests[%d]" % i
    if not isinstance(t, dict):
        errors.append("%s: must be an object" % where)
        return
    t = drop_unset(t, where, warnings)
    name = t.get("name")
    label = '%s "%s"' % (where, name) if isinstance(name, str) else where

    def err(msg):
        errors.append("%s: %s" % (label, msg))

    def warn(msg):
        warnings.append("%s: %s" % (label, msg))

    for k in sorted(set(t) - KEYS):
        err("unknown key %r (not in the schema)" % k)
    for k in ("name", "type", "run"):
        if k not in t:
            err("missing required key %r" % k)
    if "name" in t:
        if not isinstance(name, str):
            err("name must be a string")
        else:
            if not name:
                err("name is empty")
            nbytes = len(name.encode("utf-8"))
            if nbytes > 100:
                err("name is %d UTF-8 bytes (max 100)" % nbytes)
            if CONTROL.search(name):
                err("name contains control characters")
    typ = t.get("type")
    if "type" in t and typ not in TYPES:
        err("type must be one of %s" % ", ".join(TYPES))
    if "run" in t and (not isinstance(t["run"], str) or not t["run"]):
        err("run must be a non-empty string")
    for k in ("setup", "input", "input-file", "expected", "expected-file"):
        if k in t and not isinstance(t[k], str):
            err("%s must be a string" % k)
    cmp_ = t.get("comparison")
    if "comparison" in t and cmp_ not in COMPARISONS:
        err("comparison must be one of %s" % ", ".join(COMPARISONS))
    if "timeout" in t and not (is_int(t["timeout"]) and 0 <= t["timeout"] <= 600):
        err("timeout must be an integer from 0 to 600 seconds (0 or omitted means the 10 s default)")
    if "exit-code" in t and not (is_int(t["exit-code"]) and 0 <= t["exit-code"] <= 255):
        err("exit-code must be an integer from 0 to 255")
    if "points" in t:
        if not (is_int(t["points"]) and 0 <= t["points"] <= 1000):
            err("points must be an integer from 0 to 1000")
    else:
        warn("points omitted: the schema treats it as 0 (informational test, no score)")
    if "failure-details" in t and t["failure-details"] not in DETAILS:
        err("failure-details must be one of %s" % ", ".join(DETAILS))
    for k in ("show-output", "show-command"):
        if k in t and not isinstance(t[k], bool):
            err("%s must be true or false" % k)
    if typ == "io":
        if "comparison" not in t:
            err("io tests need comparison (included, exact or regex)")
        if "exit-code" in t:
            err("exit-code is only for run tests")
    elif typ in ("run", "python"):
        for k in ("input", "input-file", "expected", "expected-file", "comparison"):
            if k in t:
                err("%s is only for io tests" % k)
        if typ == "python" and "exit-code" in t:
            err("exit-code is only for run tests")
    if "input" in t and "input-file" in t:
        err("use either input or input-file, not both")
    if "expected" in t and "expected-file" in t:
        err("use either expected or expected-file, not both")
    if typ == "io" and cmp_ in ("included", "regex"):
        exp, expf = t.get("expected"), t.get("expected-file")
        if not ((isinstance(exp, str) and exp) or (isinstance(expf, str) and expf)):
            err("comparison %s needs a non-empty expected or expected-file" % cmp_)
    if typ == "io" and cmp_ == "regex" and isinstance(t.get("expected"), str) and t["expected"]:
        try:
            re.compile(t["expected"])
        except re.error as exc:
            warn("expected does not compile as a Python regex (%s)" % exc)
    if typ == "io" and cmp_ == "exact" and "expected" not in t and "expected-file" not in t:
        warn("exact comparison with no expected or expected-file: check that this is intended")


def lint(doc):
    errors, warnings = [], []
    tests = []
    if isinstance(doc, list):
        tests = doc
    elif isinstance(doc, dict):
        for k in sorted(set(doc) - {"schema", "tests", "defaults"}):
            errors.append("unknown top-level key %r" % k)
        if doc.get("schema") != "classroom50/tests/v1":
            errors.append('schema must be "classroom50/tests/v1"')
        if "tests" not in doc:
            errors.append("missing required key 'tests'")
        else:
            tests = doc["tests"]
        d = doc.get("defaults")
        if d is not None:
            if not isinstance(d, dict):
                errors.append("defaults must be an object")
            else:
                d = drop_unset(d, "defaults", warnings)
                for k in sorted(set(d) - {"failure-details", "show-output", "show-command"}):
                    errors.append("defaults: unknown key %r" % k)
                if "failure-details" in d and d["failure-details"] not in DETAILS:
                    errors.append("defaults: failure-details must be one of %s" % ", ".join(DETAILS))
                for k in ("show-output", "show-command"):
                    if k in d and not isinstance(d[k], bool):
                        errors.append("defaults: %s must be true or false" % k)
    else:
        errors.append("top level must be an array of tests or the envelope object")
    if not isinstance(tests, list):
        errors.append("tests must be an array")
        tests = []
    if len(tests) > 100:
        errors.append("%d tests (max 100)" % len(tests))
    names, total = {}, 0
    for i, t in enumerate(tests):
        lint_test(i, t, errors, warnings)
        if isinstance(t, dict):
            if isinstance(t.get("name"), str):
                names.setdefault(t["name"], []).append(i)
            if is_int(t.get("points")):
                total += t["points"]
    for n, idx in names.items():
        if len(idx) > 1:
            errors.append('duplicate name "%s" at tests[%s]' % (n, ", ".join(map(str, idx))))
    if tests and total == 0:
        warnings.append("no test carries points: nothing would be scored")
    if not tests and not errors:
        warnings.append("empty list: the assignment would have no declarative tests")
    return errors, warnings, len(tests), total


def read_text(source: str) -> str:
    """Read the file the way the CLI will: UTF-8, no byte order mark."""
    if source == "-":
        raw = sys.stdin.buffer.read()
    else:
        with open(source, "rb") as fh:
            raw = fh.read()
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        raise ValueError("the file is UTF-16 (the Windows PowerShell 5 default); save it as UTF-8")
    if raw.startswith(b"\xef\xbb\xbf"):
        raise ValueError("the file starts with a byte order mark, which the CLI rejects; save it as UTF-8 without BOM")
    return raw.decode("utf-8")


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")  # test names a Windows code page cannot print
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", help="tests file, or - for standard input")
    ap.add_argument("--quiet", action="store_true", help="print problems only")
    args = ap.parse_args()
    try:
        doc = json.loads(read_text(args.file))
    except (OSError, ValueError) as exc:
        print("cannot read %s as JSON: %s" % (args.file, exc))
        return 2
    errors, warnings, n, total = lint(doc)
    for e in errors:
        print("ERROR " + e)
    for w in warnings:
        print("WARN  " + w)
    if not args.quiet or errors:
        print("%d test(s), %d point(s) in total, %d error(s), %d warning(s): %s"
              % (n, total, len(errors), len(warnings), "FAILED" if errors else "OK"))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
