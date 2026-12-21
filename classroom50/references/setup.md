# Setup: plan, install, first classroom

Sources (verbatim in `official-wiki/`): `Home`, `Quickstart`, `Prerequisites-and-GitHub-Education`, `Installation`.
Step-by-step org setup, classrooms and rosters: `references/teacher-web.md` and `references/teacher-cli.md`.

## What Classroom 50 is

Free, open-source alternative to GitHub Classroom (Fifty Foundation). Web app at classroom50.org (a static site on GitHub Pages) and the GitHub CLI extensions `gh teacher` and `gh student`.
**No server or database**: classrooms, rosters, assignments and scores live in GitHub (org and team membership, repositories, permissions, config files in the `classroom50` repository). Grading and background work
run in GitHub Actions in the teacher's org; published data is served from GitHub Pages. Consequence: some operations happen only when an org owner is signed in and acting.
Pre-release users (before 1 July 2026) must reset: delete the org's `classroom50` repository (this removes all classrooms and student data).
Help: Discussions and Issues on `foundation50/classroom50`. Two recorded training sessions (24 July and 14 August 2026, slides and video) are linked from `Home`.

## Requirements

- A GitHub account (students too; the free plan is enough for students).
- A GitHub **organization on the Team or Enterprise plan**: Classroom 50 needs Team features, mainly GitHub Pages from a private repository. The Free plan can create the org.
- The org's plan is separate from the account: apply for the **GitHub Education** teacher benefit first, then use it to upgrade the specific org (free GitHub Team for verified teachers).
  Verification is fastest with a school email and clear proof (faculty ID photo, employment letter); allow one to two weeks.
- **The benefit must stay active all term.** If a verification lapses, the org drops to Free, GitHub disables Pages on the private `classroom50` repo, publishing stops, students cannot open assignments, and the site stays disabled
  after the plan returns: follow `Troubleshooting` entry "Publishing ... to the student site: failed" with `Failed to create deployment (status: 422)`. A 30-day Team trial ends the same way.
- **Enterprise-managed orgs** work. Two warnings look like failures and are not: `Couldn't verify the Actions spending cap` (`read failed (400)`, advisory), and branch protection that policy pins. OAuth-app restrictions:
  if Classroom 50 does not appear or cannot be granted, an owner or enterprise admin must approve it (`Troubleshooting` "My organization doesn't appear").
- **Networks**: allow the domain list in `GitHub-Integration#network-and-allowed-domains`. `classroom50.org` flagged or blocked by an ISP or filter: add an exception or change DNS resolver
  (`Troubleshooting` "classroom50.org won't load, or is flagged as unsafe"). `workers.dev` blocked breaks **Sign in with GitHub**: sign in with a personal access token (`GitHub-Integration#if-the-proxy-domain-is-blocked`).

## Install the CLIs

```sh
gh extension install foundation50/gh-teacher
gh extension install foundation50/gh-student
gh teacher --help ; gh student --help        # verify
gh extension upgrade gh-teacher              # or gh-student, or: gh extension upgrade --all
gh extension install foundation50/gh-teacher --pin <release-tag>   # pin a version
gh teacher login ; gh student login          # runs gh auth login with the scopes Classroom 50 needs
```

- No `gh auth login` first: the `login` commands do it, and any command logs you in automatically if needed. A `gh` older than 2.90 will not install an extension before you are logged in (run `gh auth login` once or update `gh`).
- Teachers sharing an org should **upgrade together**: `gh teacher init` reinstalls the org rulesets to whatever the running version expects, so an older release re-running `init` undoes protections a newer one installed
  (for example the staff exemption on the `feedback` branch lock) until someone runs the newer `init` or clicks **Fix it** in the web app's organization settings.
- Shell completion for bash, zsh, fish (`eval "$(gh teacher completion zsh)"` and so on); PowerShell is not supported. `gh teacher logout` and `gh student logout` mirror `gh auth logout`.
- Verify a download: `gh attestation verify PATH-TO-BINARY --repo foundation50/classroom50` (needs gh 2.93+ and that exact `--repo`) or compare SHA-256 with the release's `checksums.txt`.
- Build from source (development): `(cd cli/gh-teacher && go build . && gh extension install .)` from a clone of `foundation50/classroom50`.
- Released versions are tagged `vX.Y.Z` in `foundation50/gh-teacher` and `foundation50/gh-student` (monorepo `foundation50/classroom50`; web releases `web-vX.Y.Z`).
  Check the installed one with `gh extension list`; behavior documented here is for the versions in `SKILL.md`'s snapshot line.

## First classroom, in order (`Quickstart`)

1. **Set up the organization (one time)**: creates the `classroom50` repository in the org and adds a service token used by the grading and collection workflows. Web: **Set up an organization**. CLI: `gh teacher init <org>`.
2. **Create a classroom** (one course offering: roster, assignments, scores; an org can hold several).
3. **Add staff** (optional): `references/lifecycle-and-staff.md`.
4. **Add students**: adding a student to the roster invites them to the org; once joined, accept links work.
5. **Create an assignment**, optionally with a template and tests: `references/templates.md`, `references/autograding.md`.
6. Students accept and submit: `references/student.md`.
7. **Collect scores**, review on the submissions page, download a CSV.
Then: `references/lifecycle-and-staff.md` (due dates, closing, end of term), cost levers in `references/autograding.md`.
