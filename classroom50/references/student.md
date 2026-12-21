# Student side: web app and `gh student`

Sources (verbatim in `official-wiki/`): `Web-Student-Guide`, `CLI-Student-Guide`, `gh-student`.
Errors and fixes: `references/troubleshooting.md`, then `official-wiki/Troubleshooting.md`.

## What a student needs

A GitHub account. The teacher adds the student to the classroom roster, which sends a **GitHub organization invitation by email**
(GitHub only lets an org owner invite; there is no self-service join link). Accepting the invitation can happen through the email link,
through the home page of classroom50.org (**Accept and open**), through the assignment link, or implicitly through `gh student accept`.
Classroom 50 runs entirely on GitHub.

## Web flow (classroom50.org)

1. **Sign in with GitHub**. If the browser sign-in fails: **Other sign-in methods**, **Use a device code instead**, paste the one-time code on GitHub's verification page.
2. Home lists **Classroom 50 organizations**: **Open**, then **My classrooms**, then **View assignments**.
3. Assignments page: type **Individual**, **Group** or **Group (legacy)**; status **Not accepted**, **Accepted** (button **View my submission**), **Submitted**
   (shows **Last submitted**). Filters **To do**, **Accepted**, **Submitted**. A row may say **Couldn't check submissions**: refresh. Hidden assignments open only from their invite link.
4. Accept page shows type, due date, details, who you are signed in as, and the repository name. Click **Accept assignment**, wait for the checklist, then **Open repository** or
   **Go to my classroom**. Opening the link again offers **Open repository**. **Having trouble?** then **Re-run setup** repairs a repo with missing setup files or autograding not running.
5. The repository is `<classroom>-<assignment>-<username>` (all lowercase), for example `cs50-fall-2026-hello-alice`. It is **private** unless the teacher chose public (the accept page then warns
   **This repository will be public**; if the org forbids public repos a private one is created). **GitHub Pages is enabled for this assignment** means a site is published and is public even when the repo is private.
6. Accept refusals: **Not a member yet** (get added to the roster, accept the invitation, click **Check again**), **This assignment is locked.**, **Submissions are closed.** (already-accepted repos still open),
   **This assignment isn't available to you.** (not enrolled in this classroom), **Assignment not found.** (wrong link, or not published yet: a deploy takes about 20 seconds to a few minutes).
7. **Submit** = commit and push (or `gh student submit`). The **My submission** page (**Group submission** for groups) has **Show me how to submit** and **Submit from the command line**.
8. **Results**: the app does not show scores itself. **View submissions**, **View autograder details** and **View score** open the **Release** on the student's repo (score and per-test breakdown).
   Also the repo's **Actions** tab, the commit status, and the feedback pull request where the teacher comments.

## Submit-only (tag mode) assignments

A plain push is saved but **not graded**. In a repo whose workflow still has the old every-push trigger, the commit shows a passing status `classroom50/autograde-skipped` saying the push was not
graded; in a repo with the tag trigger a plain push starts no workflow at all (and costs no minutes). Grade with `gh student submit` from inside the clone, or
`git tag submit/final && git push origin submit/final` (any tag under `submit/` grades), or a milestone tag the teacher names (`git tag phase1 && git push origin phase1`).
After the teacher changes the grading setup, run `git pull` before the next push or git reports a conflict.
By default (every-push mode) each push to the default branch is graded once; a push of several commits grades once.

## Group assignments

- **Group** (team): one shared repo `<classroom>-<assignment>-group-<n>`, created by the first member to accept; access through a GitHub team.
  Teacher-formed: the accept page says **You're not in a group yet**, ask the teacher. Student-formed: **Join a group**, then **Ask to join** (opens GitHub, select **Request to join**; the group approves on GitHub), then **Check again**;
  or **Group name (optional)** plus **Create group**. **Manage my group** / **Manage group**: the creator can **Add** by username, remove, **Review join requests on GitHub**, and cannot leave; others **Leave group** (type the group name).
  Group size is capped by the assignment; over-limit shows a warning that the teacher sees too.
  CLI: founder `gh student accept <org> <classroom> <assignment> --new-team --team-name "The Sharks"`, then `gh student team add <org> <classroom> <assignment> <teammate>`; teammates then run a plain `gh student accept`.
  `gh student team list <org> <classroom> <assignment>` shows the group. Scores go to every team member who is on the roster.
- **Group (legacy)**: no group team. One teammate accepts first (repo named after them, they are **admin**) and adds the others (**Edit collaborators**, **Manage collaborators**, **Group collaborators**, **Save collaborators**;
  CLI `gh student invite <org>/<repo> <username>`). Collaborators must be org members; only enrolled collaborators receive the score. The size cap is advisory.

## `gh student` (extension of the GitHub CLI)

Install: `Installation` page. `gh student <command> --help` is the live flag list; `--verbose` / `-v` adds per-step detail. Errors go to stderr with a non-zero exit.

| Command | Purpose |
| --- | --- |
| `whoami` | print the authenticated user |
| `login` | wraps `gh auth login`, requests scopes `admin:org`, `read:org`, `repo`, `workflow` (same set as `gh teacher login`; `-s` adds scopes). Replaces the stored github.com token, so it asks for confirmation if one exists. `accept` and `submit` reuse a sufficient token or widen an under-scoped one |
| `logout` | `gh auth logout` |
| `accept <org> <classroom> <assignment>` | accepts the org invitation, creates `<org>/<classroom>-<assignment>-<username>`, writes `.classroom50.yaml` and `.github/workflows/autograde.yaml` in one commit, opens the feedback PR, sets the role (`push`, or `admin` for legacy group), prints a `git clone` command. Flags `--key <key>` (unlisted classroom URL), `--new-team`, `--team-name` |
| `invite <org>/<repo> <username>` | collaborator with push; refuses on team assignments (use `team add`) |
| `team list|add ...` | your group (founder only for `add`; classmate must be enrolled and in no other group) |
| `submit` | from inside the clone (`--key` for unlisted classrooms when the repo has no `.classroom50.yaml`) |
| `completion <shell>` | bash, zsh or fish completion |

- `accept` is idempotent: an already accepted repo gives `Assignment already accepted: <org>/<repo>` and an interrupted setup is repaired.
- `submit` snapshots tracked files plus untracked files that are not ignored (build artifacts excluded) into a temporary tree, commits with your git `user.name` and `user.email`
  (falls back to your GitHub login and noreply email; `GIT_AUTHOR_*` and `GIT_COMMITTER_*` override), and pushes as a **fast-forward, never a force push**.
  It first re-fetches `.gitignore` and `.github/` from the starter code recorded in `.classroom50.yaml` (skipped without starter code, with the built-in autograder off, or for empty repos).
  On a submit-only assignment it also pushes the `submit/...` tag (reusing an existing tag on retry, so a retry never grades twice). Roughly `git commit -am 'Submit' && git push` plus the refresh.
  It prints the assignment name, submission time and commit link. The autograding workflow itself is written once at accept time and never refreshed.
- The first commit from accepting and the empty commit that opens the feedback PR are neither graded nor counted as submissions. A teacher-side trigger update lands as a small commit that is not graded either.
- Renaming the repository breaks tracking (`Known-Limitations`). Starter files are not updated after accept except `.gitignore` and `.github/` on submit.
