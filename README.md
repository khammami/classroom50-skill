# Classroom 50 skill for Claude

Helps Claude answer questions about [Classroom 50](https://github.com/foundation50/classroom50), the GitHub-based classroom with autograding: setting up an organization and a classroom, the `gh teacher` and `gh student` commands, the web app, autograding tests, templates and troubleshooting.

It bundles a copy of the official wiki and condensed notes, checks for a newer wiki or release before it answers anything that depends on a version, and validates declarative test files the way the CLI does.

This is an unofficial project. It is not affiliated with or endorsed by the Classroom 50 project or Anthropic.

**Snapshot:** wiki commit `9887f62` (2026-12-10); `gh teacher`, `gh student` and web app 1.60.1.

## Install

### Claude Code

In a session, on Claude Code 2.1.275 or later:

```text
/plugin install classroom50 --marketplace khammami/classroom50-skill
```

On older versions:

```text
/plugin marketplace add khammami/classroom50-skill
/plugin install classroom50@classroom50-skills
```

Then ask a Classroom 50 question, or call the skill with `/classroom50:classroom50`. Claude Code may ask for permission before it runs one of the skill's scripts.

To use it without the plugin system, copy the `classroom50` folder into `~/.claude/skills/` (or a project's `.claude/skills/`) and call it with `/classroom50`.

The scripts need Python 3.8 or later. If your Claude Code session also loads the skills you uploaded to claude.ai, you may see this one twice: keep one.

### Claude on the web and desktop

1. In **Settings > Capabilities**, turn on code execution and file creation. The skill runs Python scripts, so it needs it.
2. Get this repository (`git clone`, or **Code > Download ZIP** on GitHub), then zip the `classroom50` folder itself:

   ```bash
   zip -r classroom50.zip classroom50 -x '*/__pycache__/*'
   ```

3. Open the **Plugins** page (claude.ai/plugins), choose **Add > Upload plugin**, pick the zip and turn the skill on. If your sidebar still shows **Customize**, go to **Customize > Skills** and use **Upload a skill** there.
4. Ask: "How do I add an autograded assignment with tag-based submissions?"

Anthropic's guides: [Create custom skills](https://claude.com/docs/skills/how-to) and [Use skills in Claude](https://support.claude.com/en/articles/12512180-using-skills-in-claude). On Team and Enterprise plans, an owner controls whether members can upload.

## What is inside

| Path | Contents |
|---|---|
| `classroom50/SKILL.md` | What Claude reads first: the freshness check, a routing table, the facts that decide most answers, workflows and answering rules |
| `classroom50/references/` | 9 notes: setup, teacher CLI, teacher web app, autograding, templates, lifecycle and staff, students, limitations, troubleshooting; plus a heading index of the wiki |
| `classroom50/references/official-wiki/` | Unmodified copy of the 26 pages of the Classroom 50 wiki |
| `classroom50/scripts/` | `check_latest.py`, `fetch_wiki.py`, `lint_tests.py`, `build_index.py`, `verify_notes.py` (Python standard library only) |
| `classroom50/assets/` | `tests.example.json`, a small valid tests file |
| `tests/behaviour/` | Maintainer checks of the notes against the released CLIs, grading runner and web app ([details](tests/behaviour/README.md)) |
| `.claude-plugin/` | The Claude Code marketplace manifest |

One script is useful without Claude. It checks a tests file without signing in and accepts what `gh teacher` 1.60.1 accepts:

```bash
python3 classroom50/scripts/lint_tests.py path/to/tests.json
```

To run the tests themselves on your own machine, see "Try tests on your own machine" in [autograding.md](classroom50/references/autograding.md).

## How it stays current

The wiki and the releases move, so any snapshot ages. Before a version-dependent answer the skill runs `check_latest.py`, which compares the live wiki and the release tags with the snapshot. If they moved, Claude reads the changed pages and answers from the new text. If GitHub is blocked, it uses web search when it can, and otherwise answers from the snapshot and says it may be out of date.

## Refresh the snapshot

1. Update `classroom50/references/official-wiki/` (steps in its `MIRROR-README.md`).
2. Update `SNAPSHOT` in `classroom50/scripts/check_latest.py`, the snapshot line in `classroom50/SKILL.md` and in this file, and the release tag in `classroom50/references/autograding.md`.
3. Run `classroom50/scripts/build_index.py` and `verify_notes.py`, then `tests/behaviour/run.py` against the new release. Each failure points at something to re-read.
4. Raise `version` in `.claude-plugin/marketplace.json`, so installed copies update.
5. Keep the `description` line in `classroom50/SKILL.md` free of `: ` (colon and space), which breaks the unquoted YAML.

## What was checked

- `tests/behaviour` on the 1.60.1 release (Linux): every `gh teacher` and `gh student` command and flag in the notes exists in the CLIs built from source, the test-file checker agrees with the CLI's own validation, the grading rules hold in the real grading runner, and the labels in the web notes are in the app's English strings.
- The marketplace passes `claude plugin validate`, installs in Claude Code from GitHub and from a local copy, and the skill runs its scripts from an unrelated folder.
- The wiki copy is identical to the wiki at the snapshot commit.
- Not tested: this version inside claude.ai, Windows and macOS, and anything against a real GitHub organization. Web screens were checked by their labels only; what the notes say each screen does comes from the wiki. The wiki has no Kotlin or Android autograder recipe, and the skill says so.

## License and credits

Classroom 50 and its wiki are by the [Classroom 50 project](https://github.com/foundation50/classroom50). The pages in `classroom50/references/official-wiki/` are copied unmodified from it under GPL-3.0 ([license text](classroom50/references/official-wiki/LICENSE-GPL-3.0.txt)), and the notes are condensed from them.

No license has been chosen yet for the rest of this repository, so normal copyright applies to it.
