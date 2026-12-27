# Autograding cheat sheet

Sources (verbatim copies in `official-wiki/`): `Autograding-Basics`, `Advanced-Autograding`,
`Autograder-Recipes`, `Managing-Actions-Cost`. `<Page>#<anchor>` points into those files.

## How one submission is graded

1. Tests are defined on the assignment: web form section **Autograding tests**, or
   `gh teacher assignment test add|set`. They are stored in the assignment's entry in
   `assignments.json` in the teacher's `<org>/classroom50` repository.
2. The student submits by pushing, or with `gh student submit`, depending on the assignment's
   **Submission type** (below).
3. GitHub Actions grades **in the student's own repository**: a small workflow calls the shared
   autograde runner, which fetches the grading config and runs the tests on the submitted commit.
   The **organization** pays the minutes, never the student.
4. The runner publishes a GitHub **Release** on the tag `submit/<UTC-timestamp>-<short-sha>`: score,
   per-test PASS/FAIL table and a machine-readable `result.json`. The graded commit also gets the
   status `classroom50/autograde`.
5. **Score collection** copies results into `scores.json` (in `classroom50`) on demand. The
   submissions page and both CSV exports read the collected scores, so they lag the Releases until
   you collect: **Collect now** (one assignment), **Collect all** (assignments list) or
   `gh workflow run collect-scores.yaml`. A run stops after 30 minutes. "I submitted but there is no
   score" means collect first.

The runner, tests and runtime live in `classroom50` and are fetched on every run, so fixing a test
reaches every existing student repository on the next submission (the Pages CDN can lag about
10 minutes). `Autograding-Basics#how-grading-works`

## Grading modes and related switches

| Setting | Meaning |
| --- | --- |
| **Not graded** | No score recorded. Submissions still tag, publish Releases, and open the feedback PR. The web form preselects this. |
| **Autograded** | Tests or an `autograder.py` score each submission. This is what an assignment with no `grading` setting means (the CLI writes none). |
| **Manual (enter scores by hand)** | You type each score on the submissions page, out of **Max points**. |
| Passing threshold | Advisory percentage (0 to 100) used only for badges, rollups and filters. Never changes a score. |
| **Do not use the built-in autograder** (`no_autograder`) | Accept adds no Classroom 50 files at all (no workflow, no `.classroom50.yaml`); the template's own CI runs; collection records who submitted but no scores. Org set up before 1.56: update it first (`gh teacher init <org>`). |

## Declarative tests (no grading code to write)

Three types: `io` (stdout of `run` matches `expected` per `comparison`; stderr is not compared), `run` (exit code of `run`
equals `exit-code`, default 0), `python` (pytest; points split across cases; the runner installs
`pytest` and `pytest-json-report` itself).

| Field | Rule |
| --- | --- |
| `name` | Required, unique, at most 100 UTF-8 bytes, no control characters |
| `type` | Required: `io`, `run`, `python` |
| `run` | Required shell command, executed in the **student checkout** |
| `setup` | Optional pre-command (compile). Non-zero exit fails the test |
| `input` / `input-file` | `io` only, mutually exclusive |
| `expected` / `expected-file` | `io` only, mutually exclusive, non-empty for `included` and `regex` |
| `comparison` | `io` only and **required** (no default): `included` (substring), `exact` (trimmed equality), `regex` (Python `re.search`, multiline) |
| `timeout` | 1 to 600 seconds, omit or 0 gives 10 s. Applies to `setup` and `run` separately |
| `exit-code` | `run` only, 0 to 255 |
| `points` | 0 to 1000 (the page lists it as required). A 0-point test does not change the score, but a failure still sets the autograde status to `failure` |
| `failure-details` | `full` (default), `actual-only`, `none` |
| `show-output` | `true` shows captured output even when the test passes |
| `show-command` | `true` prints the `setup` and `run` command lines in the report |

At most 100 tests per assignment. Large fixtures go in files, not inline.
`test_defaults` on the assignment sets `failure-details`, `show-output`, `show-command` for all tests
(web: **Report defaults**); a test's own value wins. `Autograding-Basics#fields`

### Two different `tests.json` shapes (the classic mistake)

| File | Where | Shape | Who writes it |
| --- | --- | --- | --- |
| The file you pass to `--tests` | anywhere **outside** the `classroom50` repo | bare JSON array | you |
| `CLASSROOM/autograders/ASSIGNMENT/tests.json` | inside the published Pages bundle | envelope with `schema`, `tests`, optional `defaults` | the **Publish Pages** workflow |

- `--tests` also accepts the envelope. With an envelope, `test set` also replaces the report defaults
  (clears them when the block is absent); with a bare array it leaves them alone.
- `gh teacher assignment test list --json > t.json` exports, `test set ... --tests t.json` imports
  (`--tests -` reads stdin). `gh teacher assignment add --tests` takes the same file.
- **Never commit a `tests.json` into `CLASSROOM/autograders/ASSIGNMENT/`.** If the assignment has tests,
  publishing overwrites it with a warning. If not, the runner fails every submission with
  `tests.json is a bare test array` or `tests.json is not a JSON object`. `Autograding-Basics#where-tests-live`
- `scripts/lint_tests.py FILE` checks either shape and gives the CLI's verdict. The CLI rejects a file saved with a
  byte order mark or as UTF-16, which Windows PowerShell 5 produces by default.

### Teacher-only files and `CLASSROOM50_BUNDLE_DIR`

- Students receive every file of the template, so keep graders out of it. Put grading scripts and fixtures
  in the `classroom50` repo under `CLASSROOM/autograders/ASSIGNMENT/`. Web: open the saved assignment,
  **Upload test files**, **Open upload page**; or commit and push.
- Nothing from the bundle is copied into the checkout. Commands start in the student checkout and reach
  the bundle through the variable: `bash "$CLASSROOM50_BUNDLE_DIR/check.sh"`, never `bash check.sh`.
  On a Windows runner the shell is `cmd.exe`: `%CLASSROOM50_BUNDLE_DIR%`.
- Call scripts through their interpreter (`bash`, `python3`); the executable bit may not survive.
- Wait for the **Publish Pages** workflow in `classroom50` before testing.
- `io` tests read hidden fixtures with `input-file` / `expected-file`, no variable needed.
- Do not put an `autograder.py` in the same directory: it wins over declarative tests and the CLI refuses
  `test add`.
- **Hidden is not secret.** The org's GitHub Pages site serves the bundle publicly, so a student who finds the
  URL can download it. Keep full solutions and private datasets out. `Autograding-Basics#teacher-only-test-files`

### Setup command, shell rules, environment

- Web **Setup command** (Advanced settings) is stored as a leading zero-point `run` test named `setup`;
  new ones start at a 120 s timeout (0 means the 10 s default). Failure sets status `failure`, later tests still run.
- Every `setup` and `run` command is a **separate shell process** in the student checkout. Files and installed
  packages persist. `cd`, `export`, aliases and virtualenv activation do not. Call tools by path
  (`.venv/bin/python -m pytest -q`). Set variables inline (`PYTHONPATH=src python3 -m pytest -q`).
- Never write to `$GITHUB_ENV` for grading variables; it cannot reach later tests.
- Output is clipped: 2,000 characters in the Release body and run Summary, 100,000 in the **Grade details** job log.
  `run` and `python` tests merge stdout and stderr in arrival order.
- The grade job stops after **15 minutes** in total (setup, installs, tests, publishing). Per-command timeouts do
  not extend it.

## Try tests on your own machine

Not on the wiki: the main repository ships an offline grader that runs a tests file through the production
runner code (`examples/declarative-tests/grade-local.py`). No GitHub account is needed.

```sh
git clone --depth 1 --branch cli-v1.60.1 https://github.com/foundation50/classroom50
python3 classroom50/examples/declarative-tests/grade-local.py tests.json FIXTURES_DIR CHECKOUT_DIR
```

- `tests.json` must be the envelope (`{"schema": "classroom50/tests/v1", "tests": [...]}`); wrap a bare array first.
  Lint it too: the runner checks less than the CLI.
- `FIXTURES_DIR` stands in for `$CLASSROOM50_BUNDLE_DIR` (an empty directory if there are none). `CHECKOUT_DIR` is the
  student repository; `result.json` and `release-body.md` are written into it, so use a copy.
- It prints the report, then `status=` and `score=`. Exit 0 means it graded, whatever the score; exit 1 means it
  could not (bad arguments or a rejected tests file).
- It **runs the test commands, and so the code in the checkout, on your computer with your rights**. Use your own
  solution or the starter; put student code in a container or VM.
- A local pass does not guarantee a pass on GitHub: the operating system and tool versions are yours, not the
  runner's, and runtime settings are not applied. For `python` tests install `pytest` and `pytest-json-report` first
  (in a virtual environment). On Windows set `PYTHONUTF8=1`, or non-ASCII output can crash it.

## Which commits grade (Submission type)

| Mode | Web label | CLI | Grades on |
| --- | --- | --- | --- |
| `every-push` (default) | **Every push to the default branch** | `--submission-mode every-push` | every push to the default branch (except the acceptance commit) and every `submit/*` tag |
| `tag` | **A tagged commit** | `--submission-mode tag` | only `submit/*` tag pushes. A plain `git push` runs nothing and costs no minutes |

- `gh student submit` pushes the branch commit then a `submit/<UTC-timestamp>-<short-sha>` tag. By hand:
  `git tag submit/anything && git push origin submit/anything`. **Any tag under `submit/` grades.**
- **Milestone tags**: `submission_tags` / web **Submission tags** (shown only with **A tagged commit**) /
  `--submission-tag` (repeatable), for example `phase1`. `git tag phase1 && git push origin phase1` grades that
  commit. Patterns use the GitHub Actions tag-filter subset (`*`, `**`, `?`, `+`, `[...]`, no `!`), at most 20 per
  assignment, exact names are safer than globs. The record still lives at the canonical `submit/*` tag and the
  Release title ends with `(via phase1)`.
- Statuses: `classroom50/autograde` means graded. `classroom50/autograde-skipped` means the student's work exists but
  was **not** graded (push in tag mode, or a tag that is not a trigger). A nothing-to-grade skip (acceptance commit,
  trigger-update commit) stays on `classroom50/autograde`.
- **Changing the mode after students accepted** needs a retrofit of each repo's workflow:
  `gh teacher assignment submission-mode ORG CLASSROOM ASSIGNMENT --tag` (or `--every-push`), optional
  `--user USERNAME`, `--dry-run`; needs the `workflow` scope (`gh auth refresh -s workflow`). Web: change **Submission type**,
  then **Update autograding triggers** in the **Actions** menu (row dialog: **Update autograding trigger**).
  Students must `git pull` afterwards. Custom autograders are never rewritten (`--update-shims=false` flips only the field).
  `Autograding-Basics#changing-the-trigger-on-existing-repositories`

## Reading results

- Per student: Release (only place with the per-test table), commit status, collected score. Submissions page rows link to
  the repo, the commit, **View autograder details** (Release), the **review** diff and **View feedback PR**.
- No score yet? In order: scores not collected (**Collect now**), Pages still deploying (a few minutes), tag-mode assignment and the student only pushed, or the assignment is not
  autograded (**Manual**, **Not graded**, or the template's own CI). `FAQ#a-student-submitted-but-i-dont-see-a-score-why`
- **Override score** (web, org owners only): the score cell offers **Add score**, **Edit score** or **Override score**. On autograded rows the original score is kept and **Clear override** restores it;
  overridden rows show a **Manual** badge and later collections leave them alone (an entry with `"override": true` in `scores.json`). `FAQ#can-i-manually-override-or-adjust-a-score`
- "Latest" follows the latest **submission**, not the latest commit. Full history: row's submission count, Releases tab,
  `scores.json` `submissions`, `gh teacher download` `results.json`.
- **Grading a specific commit**: the student pushes `git tag submit/regrade-me SHA && git push origin submit/regrade-me`.
- **Regrade** (row, or **Regrade all** in **Actions**) re-runs each repo's latest submission at its original commit.
  Never-graded repos are graded at the latest commit, repos with nothing pushed are skipped. `datetime` (submission instant)
  stays fixed, `graded_at` moves. After a pause, **Regrade all** then **Collect now**. Immutable releases keep the old Release.
- **Trust.** A collected score is feedback, not proof: grading runs where students can write. Hand-made Releases show an
  **Unverified** badge (`provenance_warning` in exports). For a final score: **Close submission**, `gh teacher download ORG CLASSROOM ASSIGNMENT`,
  re-run the tests on the clones. Not a security boundary. Late is advisory (committer date of the graded commit).
  `Autograding-Basics#how-much-to-trust-a-collected-score`
- **Exports**: web **Download scores (CSV)** (one row per student or group); CLI `gh teacher download` (one line per attempt,
  `scores.csv`, plus `result.json` and `results.json` per clone). Per-test detail is in the Releases, not in the CSVs.
  Raw record: `CLASSROOM/scores.json`. Group scores are credited to the group team's live members.
- Do not force-push or delete `submit/*` tags: collection keys on them.

## Feedback pull request

On by default (`--feedback-pr=false` disables): one long-lived PR per repo, base branch `feedback` frozen at the acceptance
commit, head = default branch, so it shows the full starter-to-latest diff. Only staff merge. Needs the org prerequisites that
`gh teacher init` sets up (re-run it if staff see **Merging is blocked**). `feedback_pr_template: true` uses the template's own
PR template as the body. `Autograding-Basics#feedback-pull-requests`

## Beyond declarative tests (`Advanced-Autograding`)

- **Precedence**: per-assignment `autograders/ASSIGNMENT/autograder.py`, then the assignment's declarative tests, then classroom default
  `CLASSROOM/autograder.py` (`gh teacher autograder set-default|show|remove`), else a vacuous pass (0/0).
- **`autograder.py` contract**: runs in the student checkout, env vars include `CLASSROOM`, `ASSIGNMENT`, `SUBMISSION_TAG`,
  `COMMIT_URL`, `RELEASE_URL`, `REVIEW_URL`, `CLASSROOM50_BUNDLE_DIR`; sibling files are at `Path(__file__).parent`. It must write
  `./result.json` (schema `classroom50/result/v1`: `score`, `max-score`, `tests[]` with `test-name`, `passed`, `score`, `max-score`)
  and exit 0 even when tests fail (non-zero exit is an infrastructure error).
- **`runtime` block** (`--runtime FILE`, web **Advanced settings**): `runs-on`, `python`, `node`, `java`, `go`, `rust`, `apt`,
  `apt-recommends`, `container`. Default is `ubuntu-latest` with Python 3.14. A container image must provide `python3`, `bash`, `curl`,
  `gh`, ideally `git`, and be publicly pullable. Self-hosted runners keep their own toolchains, need a current runner agent
  and the same tools. Changes apply on the next submission, no student-repo edit.
- **`allowed_files`**: ordered `.gitignore`-style allowlist (`--allowed-files '*' --allowed-files '!hello.py'`, one flag per pattern, at most 100).
  Files are removed before setup, so list everything the grader reads. It fails open: never use it to hide an answer key.
  Re-running `assignment add` rewrites the whole entry, so pass it again.
- **`release_assets`**: files from the working tree attached to each Release (at most 50 paths, ASCII-safe unique basenames).
- **Custom runner workflow** (`--autograder NAME`) and keeping a GitHub Classroom `autograding.json`: rare, read the page.

## Language recipes (`Autograder-Recipes`)

| Language | Runtime | Typical test |
| --- | --- | --- |
| Python | default Python 3.14, or `{ "python": "3.12" }` | `python` test `python -m pytest -q`, setup `python3 -m pip install -r requirements.txt` |
| Java | `{ "java": "21" }`, commit the Gradle wrapper | `run` test `sh ./gradlew test --console=plain`, timeout 300. Partial credit: one test per class `sh ./gradlew test --tests "CalculatorTest"`. `Permission denied: ./gradlew` means run it as `sh ./gradlew` |
| C# | runner SDK, or `{ "container": { "image": "mcr.microsoft.com/dotnet/sdk:10.0" }, "python": "3.14" }` | `dotnet restore` as setup, `dotnet test --nologo` |
| C / C++ | `{ "apt": ["valgrind"] }` for extras | compile in `setup` or `make`, then run; `io` tests need no framework |
| Rust | `{ "rust": "stable" }` | `cargo build` first, then `cargo test` |

There is **no Kotlin or Android recipe**; the Java/Gradle recipe is the closest. Say that, and do not claim Android SDK behavior the wiki
does not state.

## Cost levers (`Managing-Actions-Cost`)

Org pays; Team plan includes 3,000 minutes per month; each run bills at least 2 minutes (a `setup` job plus the `grade` job);
setup creates a $0 Actions spending cap only if the org has none. Levers by impact: (1) tag submission mode, (2) **Do not use the
built-in autograder** where not needed, (3) **Pause autograding** per assignment (**Actions** menu, disables `autograde.yaml` in every student repo)
or org-wide (stops **all** workflows in student repos), (4) self-hosted runners, (5) ask GitHub Education. Public repos are not autograded.
Work pushed while paused is not graded retroactively: **Regrade all**, then **Collect now**.
