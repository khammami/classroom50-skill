# Known limits and traps (be honest about these)

Source (verbatim in `official-wiki/`): `Known-Limitations`. There is no server: state lives in GitHub, work runs as the user or as GitHub Actions in the teacher's org.

## Security and trust

- **Students can read private templates in your org** (accept grants the classroom team read access), history included. Never commit solutions to a template. Develop privately,
  copy or squash a clean state into the registered template. A **locked** assignment is the exception until unlocked. A public template stays readable even when locked.
- **Read access reaches the template's private forks**: reusing an old GitHub Classroom starter repo (created as forks since 2024) as a template exposes those students' work.
  Register a fresh fork-free copy. `Assignment-Templates#template-requirements-and-gotchas`
- **Grading files are tamper-proof, not secret.** `CLASSROOM/autograders/ASSIGNMENT/` is served publicly by the org's GitHub Pages site (an unlisted classroom only hides the URL).
  Keep full solutions and private data out; use `failure-details` to limit what failures reveal.
- **Scores come from repos students can write to.** Treat the on-submit score as feedback. Hand-made Releases are marked **Unverified**, but deleting the newest honest Release or code running during
  grading can still shift or forge a score, and submission time is the commit date set by the student's git client. For a score students cannot influence: **Close submission**,
  `gh teacher download`, re-run the tests on the clones.
- **Pause autograding is housekeeping, not enforcement**: students have write access, including the Actions tab, and can re-enable the workflow. Use **Close submission** for enforcement.
- **Public student repos are not autograded.** Each repo's `autograde.yaml` calls the grading workflow in your private `classroom50` repo, and GitHub only lets a public repository call workflows in
  other public repositories (`classroom50` stays private because it holds the roster). Keep repos private while grading, make them public afterwards, or pair **Public** with **Do not use the built-in autograder**.
  Error text: `Invalid workflow file` with `workflow was not found` (`Troubleshooting`).

## Roster and enrollment

- Students cannot be looked up by email (GitHub API). An emailed invite is a **pending** roster row until accepted; the account fills in at the next sync. Collect usernames up front (a signup form works).
  The stored address is what you typed, not necessarily the GitHub account email.
- No self-service join link: an org owner must invite. Once the invitation is accepted, assignment links work.
- No roster self-identification at accept time: students are identified by GitHub account.

## Visibility and refresh

- **Students cannot see scores inside the app** (Release assets cannot be read cross-origin, issue #567). They open the Release or the feedback PR.
- **No notifications or webhooks.** Nothing runs while nobody is signed in. GitHub's own notifications still work.
- **State refreshes when a page loads.** Scores update only when collection runs (**Collect now**, **Collect all**, or a `collect-scores` run). If a view looks stale, reload.
- **Published changes lag**: the assignment list an accept link reads is published via GitHub Pages (about 20 seconds to a few minutes). A new or changed assignment can briefly fail or show stale data: wait and retry.

## Repositories

- Student repos are **copies, not forks**; template updates do not reach accepted repos, except `.gitignore` and `.github/` on each submit.
- **Renaming a repo breaks tracking** (found by name `<classroom>-<assignment>-<username>`). Rename it back. The one supported rename is the over-budget slug update (`Web-Teacher-Guide#updating-an-over-budget-assignment-slug`).
- **Group (legacy)** repos are named after the founder and have no group names; **Group** mode has numbered repos and team display names.
- **Group join requests happen on GitHub**, not in the app (no API). A group founder can change team membership on GitHub; the teacher's views flag **Members changed since the last refresh** and **Over the limit**.
  Grading credits only team members who are on the roster.

## Not possible today

LTI or LMS grade passback (use CSV and `scores.json` exports), live in-app scores for students, roster self-selection, per-organization sign-in scoping (classic OAuth `repo` scope is all-or-nothing; a fine-grained
token scoped to one org is the tighter path, `GitHub-Integration#reducing-what-you-grant`), separate teacher and student sign-in profiles, a fully proxy-free web app (two GitHub endpoints refuse browser CORS: the OAuth token
exchange and repository archive downloads pass through a small stateless proxy; `GitHub-Integration#the-github-proxy`).
