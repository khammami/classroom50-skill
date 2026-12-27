# Teacher web app (classroom50.org)

Source: `Web-Teacher-Guide` (wiki 9887f62, web/CLI 1.60.1). Path: GitHub org -> sign in -> one-time setup -> classroom -> assignments -> students -> invite links -> collect submissions. The page maps no create-form field to a CLI flag or `assignments.json` field (verify in `gh-teacher`). (`Web-Teacher-Guide#web-teacher-guide`)

## Prerequisites, sign-in, organizations

- Needs a GitHub org on the **Team** or **Enterprise** plan; verified educators get Team-tier **free**. State lives in the org's private `classroom50` repo, no Classroom 50 servers. (`Web-Teacher-Guide#before-you-start-github-setup`)
- Click **Sign in with GitHub**. **Other sign-in methods**: **Use a device code instead**; **Use a personal access token (classic)** (**Create a classic token**, paste, **Sign in with token**; all orgs you own); **Use a personal access token (fine-grained)** (**Organization name**, **Create a fine-grained token**, **Repository access** = **All repositories**; one org only). Token kept in this browser's local storage. (`Web-Teacher-Guide#sign-in`)
- **Classroom 50 organizations** page: **Open** on a set-up org; token chip **No service token** / **Token expiring soon** / **Token expired**; card menu **Manage token**, **Details**, **Hide from home**; invitations above the list: **Accept and open**; **Set up new organization** lists your orgs with **Set up** (Free plan: **Not supported**). (`Web-Teacher-Guide#view-your-organizations`)

## One-time organization setup

**Set up** -> **Run setup** (member privileges, GitHub Actions, $0 Actions spending cap, rulesets; creates private `classroom50` repo, workflow files, Pages) -> **Next: service token** -> **Done**. A step that can't be automated says what to set by hand; reload resumes at the same step. (`Web-Teacher-Guide#set-up-an-organization-one-time`)

Org **Settings** (owners only): (`Web-Teacher-Guide#set-up-an-organization-one-time`)

| Section | Holds |
|---|---|
| **Service token** | **Test token**, **Set a new token**, expiry |
| **GitHub Actions** | switch pausing autograding for every student repo in the org; this month's Actions minutes |
| **Member team creation** | toggle **Allow members to create teams** (setup turns it on) |
| **Organization policy** | audit of setup; **Fix it** |
| **Re-run setup** | refresh workflow files and settings after an upgrade |
| **Danger zone** | tear the org down |

Service token: fine-grained PAT, stored as secret `CLASSROOM50_SERVICE_TOKEN` in `classroom50`; used by score-collection, regrade and token-check workflows; permissions in `GitHub-Integration#4-fine-grained-pat-for-score-collection`. **Set a token**: **Token expiry** (120 days default) -> **Generate new access token** (GitHub page pre-filled; **Repository access** = **All repositories**) -> **Paste token** -> **Save token** (validated against `classroom50`). Rotate with **Set a new token**. (`Web-Teacher-Guide#add-a-service-token`)
**Test token** runs a read-only workflow (org **Members: Read**, **Actions**, staff-team visibility); failure lists missing permissions and **View run**. Run it after set/rotate or on 401/403 from collect/regrade; if it says the workflow files lack the check, **Re-run setup**. (`Web-Teacher-Guide#test-the-token`)

## Classroom and staff

**My classrooms** -> **Create classroom** (org card, or `https://classroom50.org/YOUR-ORGANIZATION`). (`Web-Teacher-Guide#create-a-classroom`)

| Field | Rule |
|---|---|
| **Classroom name** | display name |
| **Classroom slug** | auto-filled, diacritics transliterate; max 40 characters |
| **Classroom term** | optional |
| **Use an unlisted link for this classroom** | optional; unguessable URL; **Access key** (generated, own, or **Regenerate**) joins every published URL |

Result: `https://classroom50.org/YOUR-ORGANIZATION/YOUR-CLASSROOM`; adds a subdirectory (roster, assignment list) to `classroom50`.
Staff: classroom **Settings** -> **Staff and roles**: **GitHub username**, **Role**, **Add**. (`Web-Teacher-Guide#add-staff`)

## Create an assignment

Classroom **Assignments** -> **Assignment**; arrow -> **Reuse assignment** (copies name, template, tests, runtime, due date from another classroom in the org; no repos or scores). Sections: **Details**, **Repository setup**, **Submission and grading**, **Schedule and access** (most need only the first two). A changed section shows **Reset** (that section only). Finish: **Create assignment**. (`Web-Teacher-Guide#create-an-assignment`)

**Details** (`Web-Teacher-Guide#details`)

| Field | Values |
|---|---|
| **Assignment name** | name |
| **Assignment slug** | in repo names; auto-filled; classroom slug + assignment slug at most 59 characters; form warns on over-budget or collision |
| **Description** | optional |
| **Assignment type** | **Individual**; **Group** (GitHub team, **Recommended**); **Group (legacy)** (collaborators). Group types: **Max group size** (2 default). **Group** adds **Group formation**: **Teacher assigns groups.** or **Students form groups.** |

**Repository setup** (`Web-Teacher-Guide#repository-setup`)

| Field | Values |
|---|---|
| **Start with a template** | **No template** (default) or **Template repository** (search org templates, or paste `OWNER/REPOSITORY` or URL) |
| **Add a README** | no template only, off by default; initial commit or not |
| **Include all branches** | templated: copy every branch |
| **Feedback pull request** | on by default; unavailable for bare repo |
| **Advanced settings** | below |

Advanced settings of this section:

| Field | Values |
|---|---|
| **Copy About from template**, **Copy topics from template** | templated, both on |
| **Use the template's pull request template as the Feedback PR body** | templated + feedback PR; `.github/pull_request_template.md`, `pull_request_template.md` or `docs/pull_request_template.md`; else built-in body |
| **Repository visibility** | **Private** (default) or **Public** |
| **GitHub Pages** | **Off** (default); **GitHub Actions** (workflow needs `pages: write`, `id-token: write`, `actions/upload-pages-artifact`, `actions/deploy-pages`); **A branch** (branch, blank = default; folder `/` or `/docs`). Site: `https://<org>.github.io/<repo>/` |
| **Student repository access** | **Write (push)** individual; **Admin** group |
| **Repository features** | **Issues**, **Wiki**, **Projects**, **Pull requests**: **Inherit from template** (default), **On**, **Off**; no template: **GitHub default** |

**Submission and grading** (`Web-Teacher-Guide#submission-and-grading`)

| Field | Values |
|---|---|
| **Submission type** | **Every push to the default branch** (default) or **A tagged commit** (`gh student submit` or a `submit/*` tag) |
| **Submission tags** | under **A tagged commit**; one per line; Release title ends `(via phase1)` |
| **Grading** | **Not graded** (default), **Manual (enter scores by hand)** (**Max points**, 100 default), **Autograded** |
| **Built-in autograder** | **Use the built-in autograder** (preselected) or **Do not use the built-in autograder** |

**Autograding tests** (built-in autograder on; click heading to expand, **Add test**). Per test: **Test name**, **Test type** (**Input/Output**, **Run command**, **Python (pytest)**), **Setup command**, **Run command** (uploaded files in `$CLASSROOM50_BUNDLE_DIR`), **Timeout (seconds)** (0 = 10 s), **Points**, **Report options**: **Failure details shown to students** (**Full: input, then diff or expected and actual output** / **Student output only (never the expected output)** / **Failure type only (no output)**), **Output when passing** (**Include output** / **Discard output**), **Command lines** (**Show commands** / **Hide commands**). Input/Output adds **Input (stdin)**, **Expected output**, **Comparison** (**Included**, **Exact**, **Regex**). Run command adds **Required exit code** (empty = 0). pytest: no extra fields. **Report defaults**: **Default failure details**, **Include passing test output**, **Show command lines**. **Upload test files** -> **Open upload page** (saved assignment). (`Web-Teacher-Guide#autograding-tests`)

**Advanced settings** (autograder, collapsed; blank = defaults) (`Web-Teacher-Guide#advanced-settings`)

| Field | Values |
|---|---|
| **Runtime environment** | **GitHub-hosted runner** (default) or **Docker container** |
| **GitHub runner** | label; blank = `ubuntu-latest` |
| **Docker image**, **Container user** | container only; `root` if checkout fails |
| **Language versions** | Python, Node, Java, Go, Rust; Python 3.14 default |
| **Extra apt packages** | hosted only; **Install recommended packages too** |
| **Setup command**, **Setup timeout (seconds)** | new default 120; 0 = 10 s; 1 to 600 |
| **Allowed files** | `.gitignore`-style |
| **Submission release files** | one path per line, not globs |
| **Set a passing threshold** | off; percent of max; **Passing** filter |

**Schedule and access** (`Web-Teacher-Guide#schedule-and-access`): **Set a release date** (optional, lists the assignment); **Set a due date** (optional, local timezone, marks **Late**); **Lock assignment**.

## Add students

Classroom -> **Roster**. Owners only; head TAs and TAs read-only. Toolbar: **Upload roster**; arrow -> **Add member**; **Share**; **Edit**. (`Web-Teacher-Guide#add-students`)

- **Add member**: **Role** (**Student** preselected; **Teacher**, **Head TA**, **TA** for staff), **GitHub username**; optional **First name**, **Last name**, **Email**, **Section**. Email only: leave username empty, pending row. (`Web-Teacher-Guide#adding-one-student`)
- **Upload roster**: `.csv` or `.txt`; **Read the file as** **Roster CSV** (default), **GitHub usernames (one per line)**, **Email addresses (one per line)**; **Download template**; **Import**. Preview labels: **Resend invitation (expired)**, **Resend invitation (not delivered)**, **Invitation already pending**, option **Link these addresses to the matched GitHub accounts**. Cap: 50 invitations/day (org under a month old or Free), else 500. (`Web-Teacher-Guide#uploading-a-roster-file`)

| Column | Meaning |
|---|---|
| `github_id` | numeric id, first choice |
| `username` | used if no id |
| `email` | used if neither; invites by email |
| `first_name`, `last_name` | optional; or `name` (split) |
| `section` | optional label |
| `role` | `student` (default), `ta`, `hta`, `teacher` |

At least one of `github_id`, `username`, `email` per row; headers case-insensitive; unknown columns ignored. (`Web-Teacher-Guide#roster-csv-fields`)

- Email-only rows are pending until accepted; expired invitation keeps the row with **Invitation expired** (7 days); **Re-invite**. Pending-row address can't be edited. (`Web-Teacher-Guide#invitations-by-email`)
- Existing org members: org **Members** page -> select -> **Actions** -> **Add to classroom**. (`Web-Teacher-Guide#enrolling-existing-organization-members`)
- **Share** -> **Share classroom links**: **Classroom onboarding link**, **GitHub organization invitation link**. (`Web-Teacher-Guide#sharing-the-invitation-links`)
- Table columns **Member**, **Username**, **Role**, **Section** (if used), **Status**: **Enrolled**, **Invitation pending**, **Not enrolled**, **Not in organization**, **Unlinked** (+ **Invitation expired**, **Invitation failed**). Row detail: **Re-invite**, **Link account**, **Remove row**. Toolbar: **Search**, **Show**, **Group by**. Selection **Actions**: **Send invitations (N)**, **Cancel invitations (N)**, **Unenroll (N)**, **Remove rows (N)** (students only). **Edit** -> **Save changes** (one commit). **Refresh roster** (**Refreshing roster…**, **Syncing with GitHub…**). (`Web-Teacher-Guide#the-roster-view`)

## Manage groups

Assignment sidebar **Manage groups** (also a button on the submissions page). Badges: **No repository yet.**, **Members changed since the last refresh.**, **Over the limit.** Buttons: **Create group.** (optional **Group name**), **Copy groups.** (**Source assignment**; nothing created until saved), **Refresh group info.** (`teams.json`). **Unassigned students** panel; staff added from a group's **Manage** dialog under **Teaching staff**. (`Web-Teacher-Guide#manage-groups`)
**Manage** dialog: **Group name.** + **Save name**; **Visibility.** **Visible** / **Hidden**; **Members.** (**Will be added** / **Will be removed**, **Save changes**); **Danger zone.** **Delete group**. (`Web-Teacher-Guide#manage-one-group`)
**Group team missing** -> recreate team at the same group number; optional **Team maintainer**. (`Web-Teacher-Guide#recover-a-deleted-group-team`)

## Organization members

Org sidebar **Members** (owners). Columns **Name**, **Username**, **Classrooms**, **Roles** (**Owner**/**Member**), **Status** (problems only). **Invite** on a **Not in organization** row; notice **N failed invitations aren't on any roster**: **View details**, **Dismiss**, **Dismiss all**. Toolbar **Search**, **Show** (**Owners**, **Members**), classroom filter (**No classroom**). (`Web-Teacher-Guide#manage-organization-members`)
**Actions**: **Send invitations (N)**, **Add to classroom**, **Remove from classroom** (checkbox also removes from org), **Remove from organization**. Dialog previews; removals need `confirm`. (`Web-Teacher-Guide#bulk-member-actions`)

## Collect and review submissions

- Invite link: submissions page **Share** -> **How students accept** -> **Copy accept link** or **Prefer the command line?** (`gh student accept`); or link icon on the **Assignments** row. Accept creates `CLASSROOM-ASSIGNMENT-USERNAME`. (`Web-Teacher-Guide#collect-submissions`)
- **Collect now** (freshness strip, also in **Actions**): this assignment only; stamp `collected_at` in `scores.json`; **Out of date** badge; **View workflow** / **View run**. Teachers and head TAs collect; TA button reads **Refresh**. (`Web-Teacher-Guide#view-submissions`)
- Header: progress bar (click = who hasn't), due date, **Late** count, **Closed**, **Submits on every push** / **Submits by tag**, **Autograded** / **No built-in autograder** / **No autograding**. Filters: **Search**, section, **Submitted**, **On time**, **Late**, **Not submitted**, **Accepted**, **Not accepted**, **Passing** / **Failing**; sort **Newest first**, **Oldest first**, **By first name**, **By last name**. Row: latest + history, score, date, links to repo, commit, **View feedback PR** (**Review** in manage dialog), **View autograder details**; **Pending** until collected. Group: **Members** column opens the group dialog. The page lists no other columns (verify). (`Web-Teacher-Guide#view-submissions`)
- **Collect all** (Assignments page, above table): one `collect-scores.yaml` run for every assignment; asks to confirm; hidden when archived or no assignments, disabled with empty roster; banner **Collecting scores for every assignment in** (**View run**). **Include teaching staff** toggle (per browser); **No students yet**. (`Web-Teacher-Guide#collect-the-whole-classroom`)
- Score pencil: **Manual** assignments score out of **Max points**; **Autograded**: override, **Clear override**; **Manual** badge; writes `scores.json`, owners only. (`Web-Teacher-Guide#scores-and-overrides`)

**Actions** menu in order (`Web-Teacher-Guide#bulk-actions`); teachers and head TAs get collection and lifecycle items, unmarked others (verify):

| Item | Does |
|---|---|
| **Open all feedback PRs** (owners) | PR on every repo lacking one, one at a time from the browser |
| **Collect now** | this assignment |
| **Regrade all** | re-run autograder on each submitted repo's latest commit; times unchanged |
| **View workflow** / **View run** | open collect or regrade run |
| **Update student repo access** (owners) | bulk-set every student's role (read-only for grading, restore write) |
| **Update repository features** (owners) | re-apply Issues, Wiki, Projects, Pull requests |
| **Change repository visibility** (owners) | all accepted repos public or private; **Public** badge; one repo from its manage dialog |
| **Enable GitHub Pages** (owners) | apply **GitHub Pages** setting to accepted repos; row **Open GitHub Pages site**; dialog has site URL, build status, per-repo **Enable GitHub Pages** |
| **Update autograding triggers** (owners) | after a submission-type change |
| **Add autograding workflow** (owners) | add `autograde.yaml` where missing (also per row) |
| **Pause autograding** / **Resume autograding** (owners) | disable/enable `autograde.yaml` per repo (also per row) |
| **Close submission** / **Reopen submission** (owners) | block accepts, all repos read-only / restore write |
| **Lock assignment** / **Unlock assignment** | students can't access or accept |
| **Download scores (CSV)** | all submissions as CSV (`Autograding-Basics#score-exports`) |
| **Download groups (CSV)** | group/team assignments |
| **Download all submissions** | zip, built in browser; button **Clone all submissions with the CLI** |
| **Delete assignment** | type slug |

The wiki also lists a Metrics item (summary statistics); the released 1.60.1 web app has none, so do not send users
to look for it.

Row manage dialog (page names only): **Review**, flip one repo's visibility, per-repo **Enable GitHub Pages**, update workflow/triggers, pause. Full list not on page (verify).
**Download groups (CSV)** columns: `group`, `group_name`, `team_slug`, `repo`, `username`, `first_name`, `last_name`, `email`, `section`, `github_id`, `role`, `in_roster`, `note`; live membership. (`Web-Teacher-Guide#download-groups`)

## Edit, reuse, housekeeping

- **Assignments** row: copy link, clone submissions, edit, lock, **Manage assignment** (**Template access**, **Reuse in another classroom**, **Delete assignment**). Edit: assignment **Settings** (**Assignment settings**), same form; **Assignment type**, **Assignment slug** locked; **Discard changes**. (`Web-Teacher-Guide#edit-assignments-and-classrooms`)
- Classroom **Settings**: **Advanced settings** -> **Custom Pages domain**; **Clean up invite data**; **Archive** (list filter **Archived** / **All**; **Unarchive**); delete (type `YOUR-ORGANIZATION/YOUR-CLASSROOM`). (`Web-Teacher-Guide#edit-assignments-and-classrooms`)
- **Custom Pages domain**: domain or full `https://` URL; empty = `github.io`. (`Web-Teacher-Guide#using-a-custom-pages-domain`)
- Several assignments: row checkboxes (shift-click range) -> **Actions**: **Lock** / **Unlock.**, **Reuse.**, **Delete.**; **Clear selection**. One commit to `assignments.json`. **Reuse**: per-copy slug (`hw1` -> `hw1-2`). (`Web-Teacher-Guide#act-on-several-assignments-at-once`, `Web-Teacher-Guide#reusing-several-assignments`)
- **Slug too long**: assignment **Settings** -> **Slug update needed** -> **Update slug** -> **New slug** -> **Update**; **Slug update incomplete** -> **Finish update**. (`Web-Teacher-Guide#updating-an-over-budget-assignment-slug`)
- Submission type change: **Settings**, save, then **Update autograding triggers**. (`Web-Teacher-Guide#changing-the-submission-type-later`)
- Org sidebar: **Published**, **Members**, **Activity** (**Export CSV**, **Show diagnostics**), **Settings**. (`Web-Teacher-Guide#organization-pages`)

## Web action -> CLI equivalent

| Web | CLI |
|---|---|
| **Add autograding workflow** | `gh teacher assignment enable-autograder` (`Web-Teacher-Guide#bulk-actions`) |
| **Download all submissions** | `gh teacher download`, writes `scores.csv` (`CLI-Teacher-Guide#10-download-submissions`) |
| **Download groups (CSV)** | `gh teacher group list --csv` (`Web-Teacher-Guide#download-groups`) |
| **Update slug** | `gh teacher assignment rename` (`gh-teacher#assignment-rename`) |
| **Upload roster** | `gh teacher roster import` (`Web-Teacher-Guide#invitations-by-email`) |
| **Copy accept link** | `gh student accept` (`Web-Teacher-Guide#collect-submissions`) |

## Traps

- Unlisted link is obscurity, files stay public; **Access key** cannot change without re-accepts. (`Web-Teacher-Guide#create-a-classroom`)
- Fine-grained token: one org, templates elsewhere fail to copy; permissions fixed at creation. (`Web-Teacher-Guide#sign-in`)
- Off **Allow members to create teams** disables **Group**. (`Web-Teacher-Guide#member-team-creation`)
- Slug is locked after creation (except one-time **Update slug**). (`Web-Teacher-Guide#details`)
- Add a README off plus autograder off = bare repo forever. (`Web-Teacher-Guide#repository-setup`)
- **Public** repos are not autograded ("workflow was not found"). (`Web-Teacher-Guide#repository-setup`)
- Pages sites are public even for private repos. (`Web-Teacher-Guide#repository-setup`)
- Edits affect only later accepts. (`Web-Teacher-Guide#repository-setup`)
- Uploaded test files are readable by students. (`Web-Teacher-Guide#autograding-tests`)
- Release date lists only; due date marks **Late** only; use **Close submission**. (`Web-Teacher-Guide#schedule-and-access`)
- Locked blocks already-accepted students. (`Web-Teacher-Guide#schedule-and-access`)
- Inviting an existing member says "Already a member". (`Web-Teacher-Guide#enrolling-existing-organization-members`)
- Invalid roster row blocks the whole import. (`Web-Teacher-Guide#uploading-a-roster-file`)
- Members page spans the whole org; removals need `confirm`. (`Web-Teacher-Guide#manage-organization-members`)
- **Collect all** costs more Actions minutes. (`Web-Teacher-Guide#collect-the-whole-classroom`)
- Autograding stops while a repo is public. (`Web-Teacher-Guide#bulk-actions`)
- **Delete.** on several assignments has no undo. (`Web-Teacher-Guide#act-on-several-assignments-at-once`)
- Slug update only once; students run `git pull`. (`Web-Teacher-Guide#updating-an-over-budget-assignment-slug`)
- Custom Pages domain: upgrade `gh teacher` to 1.35.0 or later everywhere first. (`Web-Teacher-Guide#using-a-custom-pages-domain`)

## Not covered here

- `Web-Teacher-Guide#autograding-tests` details of report options
- `Web-Teacher-Guide#invitations-by-email` full pending-row rules
- `Web-Teacher-Guide#manage-groups` panel edge cases
