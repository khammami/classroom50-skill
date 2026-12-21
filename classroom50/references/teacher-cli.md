# Teacher CLI (`gh teacher`)

Sources: `gh-teacher`, `CLI-Teacher-Guide` (wiki 9887f62, CLI 1.60.1). `<command> --help` lists live flags.

## Conventions and global flags

- Errors go to stderr, non-zero exit. Every command accepts `--verbose` / `-v`; most that print progress accept `--quiet` / `-q`. `--json`, `--dry-run`, `--yes`, `--write` are per command. (`gh-teacher#gh-teacher-reference`)
- Short-names and slugs: `^[a-z0-9][a-z0-9-]{1,99}$`. `lost the rebase race` means retry. (`gh-teacher#roster`)

## All commands

Prefix `gh teacher`. (`gh-teacher#commands-at-a-glance`)

| Command | Purpose |
|---|---|
| `whoami`/`login`/`logout` | Print user/log in (Classroom 50 scopes)/`gh auth logout` |
| `init`/`audit`/`rotate-service-token` | Set up `<org>/classroom50`/read-only lockdown audit/replace token secret |
| `classroom add`/`list`/`edit`/`archive`/`unarchive`/`remove` | Add/list/rename or retag/archive/restore/delete config directory |
| `roster list`/`add`/`invite`/`cancel-invite` | List rows/upsert and invite/invite by email or `--file`/revoke |
| `roster sync`/`update`/`remove`/`import` | Sync with GitHub (dry run)/fix row/drop row/bulk CSV |
| `staff add`/`remove` | Staff teams |
| `assignment add`/`remove`/`list`/`reuse`/`rename` | Upsert/drop/list/copy to another classroom/rename over-budget slug |
| `assignment submission-mode`/`enable-autograder`/`lock`/`feedback-pr` | When grading fires, retrofit shims/autograder on for existing repos/lock (`--unlock`)/open or repair feedback PRs |
| `assignment test add/set/list/remove` | Declarative tests |
| `team create`/`list`/`add`/`remove`/`delete`/`copy` | Create/show/add member/remove member/delete/copy group teams |
| `group list` | Group membership vs roster |
| `autograder set-default`/`show`/`list`/`remove` | Classroom default `autograder.py` |
| `invite`/`remove`/`member list` | Org or repo invite/removal/actual members |
| `download`/`teardown` | Clone submissions, write `scores.csv`/delete every repo in the org |
| `completion <shell>` | Tab completion: `bash`, `zsh`, `fish` |

## Scopes and permissions

Default `login` scopes: `admin:org`, `read:org`, `repo`, `workflow`. (`CLI-Teacher-Guide#2-log-in`)

- `delete_repo` (`gh teacher login -s delete_repo`): `teardown`.
- `workflow` (`gh auth refresh -s workflow` on a scope error): `assignment submission-mode`, `assignment enable-autograder`.
- `admin:org`: org `invite`; org invitations in `member list`. (`gh-teacher#invite`, `gh-teacher#member-list`)
- **organization owner**: `init`. Owner/admin access to the org's repositories: `assignment feedback-pr`.

Service token (fine-grained PAT; env `CLASSROOM50_SERVICE_TOKEN` or prompt, no `--token` flag): **Resource owner** = the org; **Expiration** up to 1 year; **Repository access** **All repositories**; **Contents: Read and write** plus Read and write for Actions, Workflows, Administration; **Organization permissions** **Members: Read**. (`CLI-Teacher-Guide#create-the-service-token`)

## CLI Teacher Guide workflow

1. Create the org on github.com (CLI can't); optional template repo. (`CLI-Teacher-Guide#1-create-a-github-organization`)
2. Log in: `gh teacher login`.
3. Set up org: `gh teacher init <org>`, token, manual hardening. (`CLI-Teacher-Guide#3-set-up-the-organization`)
4. Add classroom: `gh teacher classroom add <org> <short-name> --name "<full name>" --term <term>`.
5. Invite: `gh teacher invite <org> <username>`.
6. Roster: `gh teacher roster add` / `import` / `sync`. (`CLI-Teacher-Guide#6-track-students-in-the-roster`)
7. Assignments: `gh teacher assignment add <org> <classroom> <slug> --name "<name>"`. (`CLI-Teacher-Guide#7-add-assignments`)
8. Remove people: `gh teacher remove <org> <username>`.
9. Collect scores: `gh workflow run collect-scores.yaml --repo <org>/classroom50`. (`CLI-Teacher-Guide#9-collect-scores`)
10. Download: `gh teacher download <org> <classroom> <assignment>`.

## `init`, `audit`, `rotate-service-token`, `login`

```sh
CLASSROOM50_SERVICE_TOKEN=github_pat_... gh teacher init <org>   # or omit it: prompt
gh teacher audit <org> [--json]
gh teacher rotate-service-token <org>
```

- `init` (idempotent) sets up lockdown, Actions, `classroom50` repo, Pages, branch protection, token. Flags: `--dry-run` (read-only checks; run first), `--json` (implies `--quiet`), `--yes` (skip workflow-refresh prompt). (`gh-teacher#init`)
- Manual, no API (`init` only reminds), **Settings** under **Member privileges**: **App access requests** to **Members only**; **Projects base permissions** to **No access**; uncheck repo-admin GitHub App installs and renames of protected branches. (`CLI-Teacher-Guide#manual-organization-hardening-one-time`)
- `audit`: read-only; **Verified**, **Action required**, **Confirm by hand**; non-zero exit if an API-readable field is unenforced. (`gh-teacher#audit`)
- `rotate-service-token`: env var or prompt, validated first; scope check: `gh workflow run probe-token.yaml --repo <org>/classroom50`. (`gh-teacher#rotate-service-token`)
- `login` wraps `gh auth login` (`-s` adds scopes); `whoami` prints the user; `logout` runs `gh auth logout`. (`gh-teacher#whoami--login--logout`)

## `classroom`

```sh
gh teacher classroom add <org> <short-name> [--name "<full name>"] [--term <term>] [--unlisted] [--key <key>]
gh teacher classroom list <org> [--all] [--json] [-q]
gh teacher classroom edit <org> <short-name> [--name "<full name>"] [--term <term>]
gh teacher classroom archive <org> <short-name>     # unarchive restores
gh teacher classroom remove <org> <short-name> [--yes]
```

- `--unlisted`: unguessable URL segment (web **Use an unlisted link for this classroom**); obscurity, not access control. `--key <key>`: own key, implies `--unlisted`, 4 to 64 lowercase letters or digits.
- Short-name: max 40 characters when new; not ending `-teacher`, `-hta`, `-ta`. `add` creates `classroom.json`, `assignments.json`, `roster.csv`, `scores.json` and teams `classroom50-<short-name>` plus `-{teacher,hta,ta}` staff teams. `edit` needs a flag; short-name is immutable. Archived classrooms refuse `assignment add` and `reuse`. (`gh-teacher#classroom-add`, `gh-teacher#classroom-archive--unarchive`)

## `roster`

```sh
gh teacher roster list <org> <classroom> [--json] [--quiet]
gh teacher roster add <org> <classroom> <username> [--first-name <n>] [--last-name <n>] [--email <addr>] [--section <s>]
gh teacher roster invite <org> <classroom> <email> [--first-name <n>] [--last-name <n>] [--section <s>]
gh teacher roster invite <org> <classroom> --file <path>
gh teacher roster cancel-invite <org> <classroom> <email>
gh teacher roster sync <org> <classroom> [--write]
gh teacher roster update <org> <classroom> <username> [flags as for roster add]
gh teacher roster remove <org> <classroom> <username|email>
gh teacher roster import <org> <classroom> <path-to-csv>
```

- `list`: `--quiet` prints one username per line, omits pending rows. `add`: upsert, invites to the org, adds to the classroom team; pass the same `--email` for an email-invited student. (`gh-teacher#roster-list`, `gh-teacher#roster-add`)
- `invite`: **Student role only.** Org invitation plus pending row (`sync` fills username and `github_id` after accept); expired (7 day) invitations are re-sent on the same row. Exit 0 if already member or pending; non-zero if no usable team, roster lists it pending, or send fails (statements overlap, verify). (`gh-teacher#roster-invite`)
- `--file`: one address per line, blank and `#` lines ignored, one bad line sends nothing, `--first-name`, `--last-name`, `--section` rejected. Exit `0` done, `2` rate limit left addresses uninvited, `1` failure. (`CLI-Teacher-Guide#inviting-a-student-by-email`)
- `cancel-invite`: revokes a pending invitation, its team and row; none pending: exit 0, run `sync`. (`gh-teacher#roster-cancel-invite`)
- `sync`: dry run unless `--write`; never removes rows. Exit `0` clean or applied, `1` error, `2` dry run found changes. (`gh-teacher#roster-sync`)
- `update`: only passed flags change; `--email ""` clears. `remove`: keeps org membership; email form drops a lapsed pending row. (`gh-teacher#roster-update`, `gh-teacher#roster-remove`)
- `import`: columns by header; needs `github_id`, `username` or `email`; optional `first_name`, `last_name`, `name`, `section`, `role` (never applied); one bad line commits nothing. (`gh-teacher#roster-import`)

## `staff`

```sh
gh teacher staff add <org> <classroom> <username> [--role teacher|hta|ta]
gh teacher staff remove <org> <classroom> <username> [--role teacher|hta|ta]
```

`--role` defaults to `teacher`. `teacher` and `hta` teams get write on `classroom50`, `ta` read-only. (`gh-teacher#staff`)

## `assignment add`

```sh
gh teacher assignment add <org> <classroom> <slug> --name "<name>" [flags]
```

Only `--name` is required. Slug plus classroom short-name share 59 characters. Re-adding a slug drops template, tests, allowed files, pass threshold, student permission you don't re-pass (CLI warns); lock, submission mode/tags, visibility, Pages carry forward. `--student-permission`, `--repo-visibility`, `--pages`: future accepts only. (`gh-teacher#assignment-add`)

| Flag | Meaning, default, exclusions |
|---|---|
| `--template <owner>/<repo>[@branch]` | Template repo; omit = template-less; `@branch` ignored |
| `--description <text>` | Short description |
| `--due <ISO-8601>` | e.g. `2026-09-15T23:59:00-04:00`; UTC; local zone if no offset; bare date rejected |
| `--available-from <ISO-8601>` | Lists it for everyone after this date (default: hidden, invite-link accept only); not access control |
| `--locked` | Register locked; re-add: `--locked=false` unlocks, omitting keeps |
| `--mode individual\|group\|team` | Default `individual`; group modes need `--max-group-size`, `team` also `--team-formation` |
| `--team-formation teacher\|student` | Required with `--mode team` |
| `--max-group-size <N>` | 2 to 100 |
| `--runtime <path>` | JSON: `runs-on`, toolchains, `apt`, `container` |
| `--tests <path>` | Array or `tests.json` envelope, `-` = stdin; not with per-assignment `autograder.py` |
| `--autograder <name>` | Swap reusable workflow (rare); default `default` |
| `--feedback-pr` | On by default; `--feedback-pr=false` disables |
| `--empty-repo` | Bare repos, no autograding or feedback PR; not with `--template`, `--tests`, `--feedback-pr`, `--allowed-files`, `--pass-threshold`, `--submission-mode`, `--submission-tag`, `--pages` |
| `--allowed-files <pattern>` | Repeatable `.gitignore`-style, last match wins, `!` re-includes; omit = all |
| `--student-permission <role>` | `pull`, `triage`, `push`, `maintain`, `admin`; default `push` individual, `admin` group (team mode: verify) |
| `--repo-visibility private\|public` | Default `private` |
| `--pages off\|workflow\|branch` | Default `off`; best-effort |
| `--pages-branch <name>` / `--pages-path /\|/docs` | With `--pages branch`: branch (default branch if omitted) / folder (default `/`) |
| `--pass-threshold <0-100>` | Advisory; off when omitted (not `0`) |
| `--submission-mode every-push\|tag` | Default `every-push`; `tag` grades only `submit/*` tag pushes |
| `--submission-tag <pattern>` | Repeatable milestone tag; not with `--empty-repo` |

No flag: `no_autograder`, `init_shim`, `include_all_branches`, `release_assets` (web form or `assignments.json`). (`gh-teacher#assignment-add`)

## Other `assignment` subcommands

```sh
gh teacher assignment reuse <org> <source-slug> --from <src-classroom> --to <dst-classroom> [--slug <new>] [--name "<new>"] [--json]
gh teacher assignment rename <org> <classroom> <old-slug> <new-slug> [--dry-run] [--yes] [-q]
gh teacher assignment remove <org> <classroom> <slug>
gh teacher assignment list <org> <classroom> [--json] [-q]
gh teacher assignment submission-mode <org> <classroom> <slug> (--every-push | --tag) [--update-shims] [--user <login>] [--dry-run] [-q]
gh teacher assignment enable-autograder <org> <classroom> <slug> [--add-workflows] [--user <login>] [--dry-run] [-q]
gh teacher assignment lock <org> <classroom> <slug> [--unlock]
gh teacher assignment feedback-pr <org> <classroom> <assignment> [--user <login>] [-q]
```

- `reuse`: copies every field to another classroom of the **same org** (not repos or scores); refuses an archived target; without `--slug` auto-suffixes `-2`, `-3`. (`gh-teacher#assignment-reuse`)
- `rename`: one-shot fix for an over-budget slug; renames all student repos; locked until done; old slug reserved forever. (`gh-teacher#assignment-rename`)
- `submission-mode`: flips the field and retrofits shims; `--update-shims=false` flips only the field; `--user` one repo; custom autograders refused (edit `on:` yourself, then `--update-shims=false`); `empty_repo` rejected. (`gh-teacher#assignment-submission-mode`)
- `enable-autograder`: workflow for repos accepted while `no_autograder` was set; `--add-workflows=false` clears only the field; refuses custom autograders, group/team, `empty_repo`. (`gh-teacher#assignment-enable-autograder`)
- `feedback-pr`: opens or repairs the PR on every repo; **BLOCKED**: org admin deletes a wrong `feedback` branch; **Setup incomplete**: student picks **Re-run setup**. (`gh-teacher#assignment-feedback-pr`)

## `assignment test`

```sh
gh teacher assignment test add <org> <classroom> <slug> --name "<n>" --type {io,run,python} --run "<cmd>" [options]
gh teacher assignment test set <org> <classroom> <slug> --tests <path>
gh teacher assignment test list <org> <classroom> <slug> [--json] [-q]
gh teacher assignment test remove <org> <classroom> <slug> <test-name>
```

| `test add` flag | Meaning |
|---|---|
| `--name <n>` | Required, unique; upsert key |
| `--type io\|run\|python` | Required; `io` compares stdout, `run` checks exit code, `python` runs pytest |
| `--run <cmd>` / `--setup <cmd>` | Required command, runs in the student checkout / optional command run first (compile) |
| `--points <N>` / `--timeout <s>` | Points / seconds before failure, `0` = default 10 s |
| `--input <text>` / `--input-file <name>` / `--expected <text>` / `--expected-file <name>` | `io` only: stdin and expected stdout, inline or bundled file |
| `--comparison included\|exact\|regex` / `--exit-code <N>` | `io` only, required, no default / `run` only, default `0` |
| `--failure-details full\|actual-only\|none` | Detail students see |
| `--show-output` | Show output on pass; `=false` opts out |
| `--show-command` | Print commands in report; off by default; `=false` opts out |

`add` is refused while a per-assignment `autograder.py` exists. Fixtures sit in `<classroom>/autograders/<slug>/` (`$CLASSROOM50_BUNDLE_DIR`). `set` replaces all tests (`-` = stdin) from a bare array or a `tests.json` envelope; `[]` removes all. (`gh-teacher#assignment-test`)

## `team` and `group`

```sh
gh teacher team create <org> <classroom> <assignment> [--name "<display name>"] [--member <username>]...
gh teacher team list <org> <classroom> <assignment>
gh teacher team add <org> <classroom> <assignment> <team> <username>
gh teacher team remove <org> <classroom> <assignment> <team> <username>
gh teacher team delete <org> <classroom> <assignment> <team>
gh teacher team copy <org> <classroom> <assignment> --from <assignment>
gh teacher group list <org> <classroom> <assignment> [--json | --csv]
```

`team` needs a `--mode team` assignment; `<team>` is the counter (`2`) or full slug. Members must be rostered, one group per student, size capped by `max_group_size`. `create`: if adds fail partway use `team add`. `delete` keeps the repository. `group list`: read-only; `--csv` = web **Download groups (CSV)**; `--json` wins over `--csv`. (`gh-teacher#team`, `gh-teacher#group-list`)

## `autograder`

```sh
gh teacher autograder set-default <org> <classroom> [--from <path|->]
gh teacher autograder show <org> <classroom> [--json] [-q]
gh teacher autograder list <org> <classroom> [--json] [-q]
gh teacher autograder remove <org> <classroom> [--yes]
```

`set-default` installs `<classroom>/autograder.py` from `--from` (file or `-`); with none, a diagnostic stub. `remove` prompts unless `--yes`. Named shims and per-assignment `autograder.py` are read-only from the CLI. (`gh-teacher#autograder`)

## `invite`, `remove`, `member list`

```sh
gh teacher invite [--admin] <org> <username>
gh teacher invite [-p <perm>] <org>/<repo> <username>
gh teacher remove <org>[/<repo>] <username>
gh teacher member list <org>[/<repo>] [--json] [--quiet]
```

`-p`: `pull`, `triage`, `push`, `maintain`, `admin` (repo default `push`). `remove` (org): revokes every repository, removes from all teams, cancels pending invitations. `member list`: actual membership, not the roster. (`gh-teacher#invite`, `gh-teacher#remove`, `gh-teacher#member-list`)

## `download`, scores, `teardown`

```sh
gh teacher download [--pull] [-d <dir>] <org> <classroom> <assignment>
gh teacher download --by-pattern [--pull] <org> <classroom> <assignment>
gh workflow run collect-scores.yaml --repo <org>/classroom50 [-f classroom=<classroom>] [-f assignment=<slug>]
gh teacher teardown [--yes] <org>
```

- `-d <dir>`: literal destination (default: new timestamped folder). `--pull`: `git pull --ff-only` existing clones. `--by-pattern`: every repo whose name starts `<classroom>-<assignment>-`; no `result.json` refresh or `scores.csv`. Default: team members' repos (`Missing: <username>`), writes `scores.csv`. (`gh-teacher#download`)
- Collection has no `gh teacher` command: run the workflow, the Actions tab, or web **Collect now**; `assignment=` is faster. Override a grade: edit `<classroom>/scores.json`, set `score`, add `"override": true`. (`CLI-Teacher-Guide#9-collect-scores`)
- `teardown` (typed org-name prompt; `--yes` for scripts only): dev reset. (`gh-teacher#teardown`)

## Traps

- `login` replaces stored github.com auth; a `GH_TOKEN` token can't be widened. (`CLI-Teacher-Guide#2-log-in`)
- Token: **Resource owner** must be the org; "Only select repositories" silently misses student repos; expiry gives 401/403, so `rotate-service-token`. (`CLI-Teacher-Guide#create-the-service-token`)
- A private template must live inside the org. (`CLI-Teacher-Guide#1-create-a-github-organization`)
- Org set up before 1.56: run `gh teacher init <org>` before students accept `no_autograder` repos. (`gh-teacher#assignment-add`)
- After `archive`, `accept` is blocked only once `publish-pages` runs again. (`gh-teacher#classroom-archive--unarchive`)
- `classroom remove`, `assignment remove`, `team delete` keep repos; `roster remove` keeps org membership. (`gh-teacher#classroom-remove`)
- `roster sync` exit `2` is normal (guard `set -e`); `--write` refused on archived classrooms. (`CLI-Teacher-Guide#syncing-the-roster-with-github`)
- Public repos are never autograded; `--student-permission` set to `admin` hands students repo settings. (`gh-teacher#assignment-add`)
- `lock` also blocks students who already accepted; its client-side gates are best-effort (`assignments.json` is public), only a private in-org template is enforced; `--available-from` is listing-only. (`gh-teacher#assignment-lock`)
- After `submission-mode` or `enable-autograder`, students must `git pull`; **Regrade all** can't reach commits made before `enable-autograder` added the workflow (students push once). (`gh-teacher#assignment-enable-autograder`)
- Never commit `tests.json` under `<classroom>/autograders/<slug>/`. (`CLI-Teacher-Guide#7-add-assignments`)
- Teacher-formed groups: create them before sharing the invite link. (`CLI-Teacher-Guide#manage-group-teams`)
- `teardown` deletes **every** repository in `<org>` and needs the non-default `delete_repo` scope. (`gh-teacher#teardown`)

## Not covered here

- `gh-teacher#init`: step list, scripts
- `gh-teacher#roster-sync`: degraded-read rules
- `gh-teacher#roster-import`: per-row routing
- `gh-teacher#dual-roles-staff-who-are-also-students`: role column effects
- `gh-teacher#group-list`: CSV columns, ordering
- `gh-teacher#contributing`: extension README link
