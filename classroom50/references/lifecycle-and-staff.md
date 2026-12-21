# Course lifecycle, lock/close, staff roles

Sources (verbatim in `official-wiki/`): `Course-Lifecycle-and-End-of-Term`, `Staff-TAs-and-Multiple-Teachers`.
Command syntax: `references/teacher-cli.md` and `official-wiki/gh-teacher.md`.

## Hide, release, lock, close: four different things

| Control | Where | What it does | What it does not do |
| --- | --- | --- | --- |
| Hidden (default) | automatic | Not listed on the student assignments page. Students can still accept through the invite link | |
| **Release date** | assignment form | Lists the assignment for everyone once the date passes | Not access control: the invite link works early, already-accepted students always see it. Nothing unlocks at that date |
| **Lock assignment** | **Schedule and access**, or **Actions** menu. CLI `gh teacher assignment add --locked`, `gh teacher assignment lock` (`--unlock` to reverse) | Students cannot see or accept it. For a private template inside the org the classroom team loses read access; unlocking restores it | Does not touch repos already created. Saving other settings keeps it locked. You must unlock by hand |
| **Close submission** | submissions page **Actions** menu | Blocks new accepts and makes every student repo (group and team too) **read-only**. Students keep read access. **Reopen submission** restores write | Does not grade. Collect scores first |
| **Update student repo access** | same menu | Finer control (for example read-only while grading, write afterwards) | |
| Due date | assignment form | A label: later submissions are marked **late**, nothing is blocked, autograding keeps running | Not a cutoff. Only closing enforces |

Limits to state honestly (`Known-Limitations`): students have write access to their repos, so **Pause autograding** is housekeeping and a student can re-enable the workflow;
only **Close submission** enforces. Locking hides an assignment and, for a **private in-org** template, removes the team's read access; a public template stays readable.

### Timed assessment (exam) recipe

Prerequisite: the template repository is **private and inside the classroom's organization**. Locking a public template only hides the
assignment in Classroom 50; anyone can still read the repository.
1. Create the assignment locked (**Lock assignment** on, or `--locked`).
2. At the start, unlock (**Lock assignment** off, or `gh teacher assignment lock ... --unlock`).
3. Send students the invite link.
4. At the end, lock again to stop late accepts (existing repos are kept). Optionally **Close submission** as well, which makes the repos read-only (see the table).
To preview as a student, accept from a separate student account or add yourself to the roster. An org owner keeps `admin` on their own
assignment repository, so only a separate student account shows the exact student experience.

## Updating starter code after students accepted

- A student repo is a **copy** (not a fork) of the template at accept time. Template edits reach **future accepts only**; late accepters get newer content,
  so freeze the template if identical starts matter.
- `.gitignore` and `.github/` are re-fetched from the template on **every** `gh student submit`. Starter code and README are not.
- Tests, runtime and autograder logic live in `classroom50`: fix them any time, then regrade.
- Anything else: announce it, or script it (`gh teacher download` clones every repo, then push a fix or open a PR per student).

## End of term, in this order

1. Close or lock assignments (**Close submission** per assignment; **Lock** works on a whole selection from the **Assignments** page **Actions** menu).
2. Final collection, then **Download scores (CSV)**; **Download all submissions** (zip of latest submissions) or `gh teacher download` (clones everything, writes `scores.csv`).
3. `gh teacher classroom archive <org> <classroom>` hides it, blocks new accepts after the next publish run, refuses new assignments; student repos untouched; `unarchive` reverses.
   If you invited by email, run **Clean up invite data** (classroom **Settings**) first. `gh teacher roster sync <org> <classroom> --write` does less and is refused once archived.
4. Optional: archive student repos on GitHub with `gh repo archive` (the page gives a listing command that skips `classroom50` and templates; there is no bulk action in Classroom 50).
5. Removing students: unenroll removes roster and classroom-team membership only (never deletes repos); removing from the org revokes access and still deletes nothing.

**Next term**: `gh teacher assignment reuse <org> <slug> --from <classroom> --to <classroom>`; web **Reuse in another classroom** (row **Manage assignment** dialog).
Copies every field (template, tests, runtime, due date: update it). Repos, scores and groups are not copied. **Copy groups** / `gh teacher team copy` carries groups between assignments of one classroom.

**Destructive**: **Tear down organization** (org settings **Danger zone**) or `gh teacher teardown` deletes **every** repository in the org, not only Classroom 50's, plus classroom teams.
It needs the `delete_repo` scope (`gh teacher login -s delete_repo`). Export scores and download submissions first. Never suggest it for ordinary cleanup.

## Roles

| Role | On GitHub | Can |
| --- | --- | --- |
| **Teacher** | organization **owner**, on the classroom teacher team | everything, including org and classroom settings |
| **Head TA** (`hta`) | org member, head-TA team | write `classroom50`, manage the classroom, **Collect now**, regrade, review and merge feedback PRs; not an owner |
| **TA** (`ta`) | org member, TA team | read `classroom50`, view submissions and scores, review and merge feedback PRs; no collection (a **Refresh** button re-reads collected data) |
| **Student** | org member, classroom team | accept and submit |

- A role is membership of a GitHub team, so adding staff sends a **GitHub invitation** that must be accepted.
  Web: classroom **Settings**, **Staff and roles**; or roster **Add member**. CLI: `gh teacher staff add <org> <classroom> <user> --role teacher|hta|ta`
  (**the default is `teacher`, which makes that person an organization owner**). `gh teacher staff remove` removes the role, not org membership.
- `gh teacher roster invite` has **no `--role`**: students only. Staff by email: web **Upload roster** with a **Role** column; Teacher rows show a warning.
- TAs read the roster from `roster.csv` (the student team is secret), cannot see pending invitations (owner-only), and get write access to student repos only after the
  next collection run, so a fresh repo shows **Not visible** to staff until then.
- Staff can also push to student repos and to the `feedback` branch: grant TA and head TA to people you trust with student work. For FERPA-style limits keep the teacher role small.
- Dual roles (staff who also enrolled as students) are allowed: access follows the highest role (`teacher > hta > ta > student`); **Unenroll** drops only the student side.
- Organizations: one org can hold many classrooms (a classroom per term or section). Separate orgs per teacher for school-wide adoption; one org per academic year for very large courses.
  Each org needs its own one-time setup (plan upgrade, setup run, service token).
