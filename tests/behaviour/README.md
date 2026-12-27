# Behaviour checks

For maintainers. The skill does not need any of this. `run.py` compares what the notes say with the released Classroom 50 code:

| Suite | Checks | Needs |
|---|---|---|
| `cli` | every `gh teacher` / `gh student` command and flag in the notes exists | the two CLIs |
| `validator` | `scripts/lint_tests.py` accepts and rejects the same tests files as the CLI | `gh teacher` |
| `runner` | the grading rules in `references/autograding.md`, run through the real grading runner | `--upstream` |
| `labels` | bold UI labels in `teacher-web.md` and `student.md` exist in the app's English strings | `--upstream` |

## Run

Use the release the skill's snapshot names (1.60.1 here):

```bash
git clone --depth 1 --branch web-v1.60.1 https://github.com/foundation50/classroom50 /tmp/classroom50
gh extension install foundation50/gh-teacher
gh extension install foundation50/gh-student
python3 tests/behaviour/run.py --upstream /tmp/classroom50
```

To test another version of the CLIs than the installed one, build it from a checkout (`go build` in `cli/gh-teacher` and `cli/gh-student`) and pass `--gh-teacher PATH --gh-student PATH`.

`-k cli|validator|runner|labels` runs one suite; `-v` lists passing checks too. The `python` test type is checked only if `pytest` and `pytest-json-report` are installed.

## Safety

- The CLIs are run with a host that does not exist (`github.invalid`) and a dummy token, so nothing reaches GitHub. The validator suite relies on `assignment add` validating `--tests` before it signs in.
- The `runner` suite executes the small shell commands written in `run.py`, and the upstream runner, on your machine.

## When a check fails

A failure names the note and the claim. Re-read the wiki page and the release, then fix the note, the linter or, if the product changed, the check.
