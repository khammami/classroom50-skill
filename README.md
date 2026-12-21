# Classroom 50 skill for Claude (claude.ai)

A Claude skill that answers Classroom 50 questions from the official wiki and checks whether the wiki or the CLI and web releases moved on before it answers. Built 2026-12-19 to 2026-12-21 because this project's practicals are handed out and graded with Classroom 50. File: `classroom50-skill.zip` (not tracked here: build it from the repository root with `zip -r classroom50-skill.zip classroom50`).

## Install

1. In claude.ai, turn on "Code execution and file creation" (Settings > Capabilities). Skills need it.
2. Customize > Skills: upload `classroom50-skill.zip`, then switch the skill on.
3. Test with "How do I add an autograded assignment with tag-based submissions?".

Skills are available on the Free, Pro, Max, Team and Enterprise plans. On Team and Enterprise an owner can turn off member uploads.

## Contents (45 files, about 900 KB unzipped, 301 KB zipped)

- `SKILL.md`: Step 0 freshness check, a routing table, the facts that decide most answers, workflows and answering rules. The description is 195 characters (limit 200).
- `references/`: 9 notes: setup, teacher CLI, teacher web app, autograding, templates, lifecycle and staff, students, limitations, troubleshooting. Plus `wiki-index.md`, a page table and heading index with line ranges and anchors (searched with grep, never read whole).
- `references/official-wiki/`: unmodified copy of the 26 pages of the Classroom 50 wiki at commit `9887f62` (GPL-3.0), with `LICENSE-GPL-3.0.txt` and `MIRROR-README.md`. The wiki's `slides/` folder (two large PDFs) is not mirrored.
- `scripts/` (Python standard library only): `check_latest.py`, `fetch_wiki.py`, `lint_tests.py`, `build_index.py`, `verify_notes.py`.
- `assets/`: `tests.example.json`, a small valid declarative tests file.

## Freshness

Bundled snapshot: wiki commit `9887f62` (2026-12-10), `gh teacher`, `gh student` and web app 1.60.1, unchanged on 2026-12-21. The wiki and the releases keep moving, so the snapshot ages.

Before a version-dependent answer the skill runs `python3 scripts/check_latest.py`: exit 0 = snapshot is current, 10 = newer wiki or release, 20/21 = network blocked or only partly reachable. On 10 it runs `fetch_wiki.py --diff --show` (or `--grep` / `--page`) against the live wiki and answers from the fresh text. On 20/21 it falls back to web fetch/search, or to the snapshot with a warning. The check uses `git ls-remote` (plain HTTPS as a fallback) and never the GitHub API, which is rate limited for anonymous calls.

## Refresh the bundle

Attach the current `classroom50-skill.zip` (or clone this repository) to a new session and ask Claude to refresh the skill from the Classroom 50 wiki. The work: re-mirror the wiki pages (steps in `classroom50/references/official-wiki/MIRROR-README.md`), bump `SNAPSHOT` in `scripts/check_latest.py` and the figures in `SKILL.md`, run `scripts/build_index.py` and `scripts/verify_notes.py`, re-read the notes it flags, validate with the skill-creator `quick_validate.py`, package with its `package_skill.py`, upload.

Keep the `description` line in `SKILL.md` free of `: ` (colon plus space). An unquoted colon there breaks the YAML header and the validator rejects it.

## What was checked

- The 26 mirrored pages are byte-identical to the wiki at commit `9887f62`. `verify_notes.py` reports no error and no warning: every `<Page>#<anchor>` citation in `SKILL.md` and the notes resolves to a heading, every path they name exists, every `--flag` and `gh teacher` / `gh student` command path appears in the wiki. Bold labels, numbers with units and backticked names in the notes were compared with the wiki text and the mismatches fixed. The anchor rule behind the index resolves all 354 internal anchor links of the wiki.
- `lint_tests.py` agrees with the official `tests-v1` JSON schema on 146 generated test files (0 mismatches); it adds the two rules the schema cannot express (unique names, at most 100 UTF-8 bytes). `check_latest.py` and `fetch_wiki.py` were run live, and the scripts were run from a fresh unzip. The skill-creator validator passes on the final package.
- Not tested: the skill has not been run inside claude.ai, so whether Claude picks the right reference for a given question is unconfirmed, and so is network access to GitHub from its sandbox. No independent reviewer read the notes (the helper agents were stopped by a usage limit); `references/teacher-cli.md` and `references/teacher-web.md` were drafted by helper agents and checked mechanically, not sentence by sentence. The plain-HTTPS and raw-page fallbacks in `check_latest.py` and `fetch_wiki.py` were written but not run. There is no condensed note on architecture (repositories, teams, rulesets, tokens, glossary): those questions go to the wiki pages through the index. The wiki has no Kotlin or Android autograder recipe, and the skill says so. Labels and behaviour are from the 1.60.1 wiki.

## Licence

The wiki pages in `classroom50/references/official-wiki/` are copied unmodified from github.com/foundation50/classroom50 (GPL-3.0); the licence text is in `LICENSE-GPL-3.0.txt` next to them. The notes in `classroom50/references/` are condensed from those pages. Keep the licence file and `MIRROR-README.md` with the pages if you share the skill. This repository declares no separate licence for `SKILL.md` and the scripts.

## Sources

- https://github.com/foundation50/classroom50/wiki
- https://github.com/foundation50/classroom50
- https://github.com/foundation50/gh-teacher
- https://github.com/foundation50/gh-student
- https://support.claude.com/en/articles/12512198-how-to-create-custom-skills
- https://support.claude.com/en/articles/12512180-use-skills-in-claude
