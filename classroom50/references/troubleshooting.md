# Troubleshooting: symptom, cause, fix

Source (verbatim in `official-wiki/`): `Troubleshooting` (headings are the error messages, so grep the message text), `FAQ`.
Every heading of both pages is listed with its anchor in `references/wiki-index.md`. This file covers the entries that come up most.
For anything else: `grep -n -i "message text" references/official-wiki/Troubleshooting.md`, then read that section.

## First moves

- `--verbose` / `-v` on any `gh teacher` or `gh student` command shows each REST call, status, raw `git` output and metadata writes. `GH_DEBUG=api` logs raw requests and responses. `--quiet` / `-q` trims output.
- "the network connection appears stalled": every API request has a 60 s limit, git transfers fail after about 30 s without data (10 min per repo backstop). Re-run: `gh student submit` is safe to repeat, `gh teacher download`
  skips the stalled repo and lists failures (re-run, delete a clone whose pull keeps failing), commands that write (`init`, `roster add`, `assignment add`, `accept`) check existing state first so a re-run resumes.
- Is a page or action stale? State refreshes on page load, scores only after collection, published data after a Pages deploy (20 s to minutes).

## Teacher: organization and sign-in

| Symptom | Cause and fix |
| --- | --- |
| Organization does not appear | Grant it in Classroom 50's OAuth settings (**Grant**; **Request access** if the org restricts third-party apps, then an owner approves at the org's `oauth_application_policy` page); **Configure SSO**; accept the org invitation; sign out and in; **Refresh** (list cached 10 min). CLI check: `gh auth refresh -s read:org,admin:org` then `gh api user/memberships/orgs --paginate --jq '.[] | [.organization.login, .state, .role] | @tsv'`. The CLI and web tokens are separate |
| `missing admin:org OAuth scope; run gh teacher login to grant it` | run `gh teacher login` |
| `you must be an admin of ... to invite members` | you must be an organization **Owner** (team admin is not enough for the invitation API) |
| Resource protected by organization SAML enforcement; student: "Couldn't confirm your membership ..." | authorize SSO for the org first (**Configure SSO** on Classroom 50's OAuth settings), then retry |
| `Couldn't reach the sign-in service`, `redirect_uri is not associated with this application`, classroom50.org flagged | `Troubleshooting` "Reaching classroom50.org and signing in" |
| `Couldn't verify the Actions spending cap` | advisory on enterprise-managed orgs, setup continues |

## Teacher: roster and invitations

- **Invitation expired** (GitHub org invitations last **7 days**): row keeps an **Invitation expired** badge. One student: roster row, **Re-invite**. Several: select rows, **Actions**, **Send invitations (N)**. Whole class: upload the roster
  again (**Resend invitation (expired)** in the preview). CLI: `gh teacher roster invite <org> <classroom> <email>` again. Daily invitation limit: 50 (orgs under a month old or on the free plan), otherwise 500.
- **Already an org member, but not on the roster**: org membership and classroom enrollment are separate, an invite does nothing for an existing member (**Already a member or already invited, so no new invitation was sent.**).
  Org **Members** page, select the rows, **Actions**, **Add to classroom**; or upload usernames or a roster CSV; CLI `gh teacher roster add <org> <classroom> <username>` (or `roster import`).
  Rows with only an email or a name stay **Unlinked**: **Link account**, **Re-invite**, or **Remove rows**.
- "already a member" / "already has a pending invitation": `roster add` and `roster import` report it and exit 0 (safe in scripts); `roster invite` prints `skipped` and points at `roster sync`; `gh teacher invite <org> <user>` (org invitation) fails non-zero.
- More roster CSV and sync errors (`row has no username, github_id, or email`, `github_id ... is not this account's id`, `roster sync exits 1`, `a cell contains a line break`, `invite-...` teams): `references/wiki-index.md`, section "Inviting students and managing the roster".

## Creating and accepting assignments

| Symptom | Cause and fix |
| --- | --- |
| `template <owner>/<repo> has no commits` | push at least one commit (a README is enough). If it has commits and an old CLI still says so, upgrade the CLI |
| "the classroom may not exist yet, or its publish-pages workflow may not have run" | setup not finished or Pages has not deployed: wait a few minutes |
| "assignment X is not registered" | typo, or not added yet |
| "template ... is not accessible to you" / **Template not found** / 404 | private template not shared with the student (`Troubleshooting` "Template not found") |
| "assignment X is locked by your teacher" | locked: wait for unlock |
| "assignment X is closed to new submissions" | **Close submission** used: teacher reopens |
| "the repository name ... is over GitHub's 100-character limit" | `<classroom>-<assignment>-<username>` too long. Student cannot fix it; teacher renames the slug once (`gh teacher assignment rename`, or **Updating an over-budget assignment slug**) |
| `Assignment already accepted` | not an error: the repo exists, work untouched. `gh repo view` gives the clone URL |
| Accept page loads forever, or "isn't published yet" | Pages deploy takes at least 20 s. Wait and reload; teacher checks the publish workflow succeeded under **Actions** of `<org>/classroom50`; the student must have accepted the org invitation |
| "Publishing ... to the student site: failed", `due to in progress deployment` | your change **is saved**; Pages deploys one version at a time; the lock clears within about 10 minutes; **Wait, then Retry** |
| same banner with `Failed to create deployment (status: 422)` | usually Pages was disabled (plan lapse): see `Prerequisites-and-GitHub-Education` and that Troubleshooting entry |
| **Couldn't copy the template**: OAuth App access restrictions (403) | template is a fork of a repo in another org: get that org to approve Classroom 50, or copy into a fork-free repo |
| `autograder <name> not published yet` on accept | custom autograder YAML missing or malformed |

## Submitting and grading

| Symptom | Cause and fix |
| --- | --- |
| `.classroom50.yaml not found in this clone, and ...` on `gh student submit` | wrong directory (`cd` into the clone); unlisted classroom (`--key <key>`); wrong key; repo made by hand (commit and `git push`). Repos from empty-repository or no-autograder assignments never have the marker; that fallback is by design |
| `this repository was updated by your teacher (it now carries .classroom50.yaml)` | `git pull`, then `gh student submit` |
| Pushed but no grade | confirm the push landed on the default branch and that `autograde` ran in **Actions** |
| "push not graded" (`classroom50/autograde-skipped`) | tag mode. Use `gh student submit` or `git tag submit/final && git push origin submit/final` (or a milestone tag). No workflow run at all is also normal in tag mode |
| "tag is not a submission trigger" | tag matches neither `submit/*` nor a configured milestone (case-sensitive). Teachers: the repo's workflow is on the wrong trigger. `gh teacher assignment submission-mode <org> <classroom> <assignment> --tag` (or `--every-push`), or **Update autograding triggers**; students then `git pull` |
| `Invalid workflow file`, `workflow was not found` | the repo is **public**; public repos are not autograded. Make it private: row manage dialog **Make repository private**, or **Change repository visibility**, **Private**, **Apply to all**; set the assignment's **Repository visibility** to **Private** (`--repo-visibility private`) for later accepts |
| `pytest: not found` / exit 127 | old workflow files: `gh teacher init <org>` and accept the refresh prompt; or a custom setup replaced the Python environment |
| `gh: command not found`, **Check runner tools** fails | self-hosted runner or container missing `gh`, `curl`, `python3`, `bash` (`git` only warns) |
| `tests.json is a bare test array` / `tests.json is not a JSON object` | someone committed `tests.json` into `CLASSROOM/autograders/ASSIGNMENT/`. Delete it, push, put tests on the assignment (**Autograding tests**, `test add`, or `test set ... --tests FILE`, which accepts both shapes), wait for **Publish Pages** |
| `bash: check.sh: No such file or directory` | bundle files are not in the checkout: `bash "$CLASSROOM50_BUNDLE_DIR/check.sh"` (`%CLASSROOM50_BUNDLE_DIR%` on Windows) |
| Feedback PR "Merging is blocked" | owner sees "Merge without waiting for requirements to be met": ruleset from an older release, re-run `gh teacher init` or **Fix it** (every teacher `gh extension upgrade gh-teacher` first). TA with no merge button: **Collect now**, then reload. TA blocked: staff team missing from the exemption list, **Fix it** or `init` |

## Collection and download

- `collect-scores` warns "collected 0 submissions": usually the `CLASSROOM50_SERVICE_TOKEN` cannot read student repos (a fine-grained PAT returns 404 for out-of-scope repos). Needs **Repository access: All repositories** (student repos are created on demand),
  **Contents**, **Actions**, **Workflows**, **Administration** at **Read and write**, org **Members** at **Read**. Fix: `gh teacher rotate-service-token <org>`, or **Test token** under **Service token** in the org **Settings**.
  401/403 means bad or expired token or missing `Members: Read`, **unless the log says GitHub is throttling**: then wait and rerun, do not rotate. Also check autograding is not paused and that tag-mode students actually submitted.
- "no staff access was granted": a **notice** means no staff team exists (ignore when solo); a **warning** means an empty or missing team (check roles on the roster page, collect again).
- A team "already exists but wasn't created by Classroom 50": give the team access to the `classroom50` repo under **Repositories**, or delete it.
- "The collection run failed.": open the failing `collect-scores.yaml` run in `<org>/classroom50` **Actions**; most often an expired or under-scoped token.
- `gh teacher download` clones nothing: `<org>/classroom50` exists, the classroom team has members, the assignment is registered (`gh teacher assignment list`), repos exist; re-run with `-v`; `--by-pattern` ignores the roster.

## When nothing matches

Filing an issue (end of `Troubleshooting`): attach `-v` output. Questions and ideas go to Discussions, bugs to Issues on `foundation50/classroom50`.
