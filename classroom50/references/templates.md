# Assignment templates and repository shapes

Source (verbatim in `official-wiki/`): `Assignment-Templates`. Flags: `gh-teacher#assignment-add`.
A worked example sits in the main repo at `templates/example-assignment/`.

## What a student gets: six shapes

| Shape | Set with | Student repo | Autogrades |
| --- | --- | --- | --- |
| **Template** | `--template ORG/REPO` (web template field) | copy of the template + control files | yes |
| **Template, own CI** | `no_autograder: true` (web **Do not use the built-in autograder**) | exact copy, no Classroom 50 files; the template's own CI runs | no scores, collection records who submitted |
| **Template-less with a README** | omit `--template` (web **No template**, **Add a README** on) | README + control files | yes |
| **Template-less with a README, no autograder** | `no_autograder: true`, no template | only the README | no scores |
| **Template-less, no README** | `init_shim: true` (**Add a README** off, autograder on) | control files only | yes |
| **Empty repository** | `--empty-repo` | totally bare: no commits, no control files, no feedback PR | never |

- Shape changes affect **future accepts only**. Turning the built-in autograder **on** later has a follow-up: **Add autograding workflow**
  (submissions page) or `gh teacher assignment enable-autograder`. **Assignment type** (individual or group) is locked once set.
- Only the **default branch** is copied unless **Include all branches** (`include_all_branches: true`) is on (template shape only).
  `--template repo@branch` is ignored with a warning: change the template's default branch instead.

## Layout of a template repository

```text
README.md                  student-facing description (what they see on their copy)
.gitignore                 optional, re-fetched on every gh student submit
.github/                   optional, re-fetched on every gh student submit (linters, formatters, non-autograde CI)
pull_request_template.md   optional, can become the feedback PR body
<starter code>
```

**Never put `.github/workflows/autograde.yaml` in the template.** `gh student accept` writes it; a template copy is clobbered by submit's `.github/`
re-fetch and double-grades or breaks grading. It is the one reserved workflow name. Autograding logic lives in `classroom50`, not the template.

## Set up

1. Create the repo with at least one commit, 2. set visibility, 3. **Settings**, **General**, tick **Template repository**,
4. `gh teacher assignment add <org> <classroom> <slug> --name "Hello" --template <org>/<template-repo>`.
The **slug** is what students pass to `gh student accept <org> <classroom> <slug>`. Result: `<org>/<classroom>-<slug>-<username>` (lowercased).

## Template visibility

Public always works. Private works only **inside your organization** (registering grants the classroom team read access, on every save). A private template
outside the org is rejected. Enterprise "internal" works. A **locked** assignment gets no team grant until unlocked. Only an **org owner** can grant:
when a head TA or TA saves, the save succeeds with a warning and an owner must save again before students can accept.

## Gotchas

- Template needs at least one commit (a just-pushed one may be misreported for a minute: retry).
- **Fork of a repo in another org**: GitHub also checks that org's OAuth-app restrictions, so accept can fail with HTTP 403 naming OAuth App access restrictions.
  Fix: have the upstream org approve Classroom 50, or copy into a fork-free repo.
- **Private template that has forks**: GitHub gives private forks the template's team access, so the whole roster could read old student forks (GitHub Classroom
  created student repos as forks since 2024). The form and CLI warn. Do not reuse such a repo; copy its contents into a new repo and flag that as the template.
  Locking does not undo the exposure. Remove the forks from the team (org **Teams**, classroom team, **Repositories**).
- GitHub's generate-from-template copies files, not settings. Classroom 50 compensates: About text and topics (**Copy About from template**, **Copy topics from template**,
  default on, web accept path only), repository features (Issues, Wiki, Projects, Pull requests inherit the template unless forced; **Update repository features** fixes
  existing repos).
- One template can serve many assignments, but each accept copies the template **as it is at that moment**, and `.gitignore` plus `.github/` changes propagate to every
  assignment that shares it on the next submit.
- Starter code and README are not re-fetched after accept; they belong to the student.
