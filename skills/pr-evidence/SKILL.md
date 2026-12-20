---
name: pr-evidence
description: Set up a project so every pull request must carry real evidence (screenshots, real responses, a reproducing test) before it is ready for review, enforced by a required GitHub check.
disable-model-invocation: true
---

# PR evidence

Sets up the **evidence policy** in the current project: every PR shows its change working, from a real run, before it is ready for review, and a required check refuses it otherwise. The policy and its verification are the same in every project; what counts as a visual change, and how to capture one, comes from the project.

## The policy

These hold in every project this skill sets up. Change them only when the user asks.

- **A gate, not an instruction.** A required status check named `evidence` judges the PR description. An agent can lose an instruction as its context grows; it cannot merge past a red check, and the failure tells it what is missing.
- **The gate runs from the base branch.** `pull_request_target` runs the workflow and its script as they are on the default branch and never checks out PR code, so a PR cannot loosen the rule that judges it. It reads the live PR, so a re-run sees the current description.
- **Readiness.** A draft is skipped; the check applies once the PR is ready for review. Agents open drafts, add evidence, then mark them ready.
- **What counts**, in a `## Evidence` section. Template hints (HTML comments) and prose alone never count.

  | Change | Required |
  | --- | --- |
  | Any change | A screenshot or recording, or a fenced code block of real output |
  | Visual: a file under `rules.visual` | At least one screenshot or recording |
  | Bug fix: `fix:` title or `bug` label | A changed test file, and its output in a code block (failing before the fix, passing after) |
  | Only `rules.exempt` files (docs) | Nothing: skipped |

- **The author collects the evidence** in its own development environment, where the app, devices and credentials are. CI captures nothing.
- **Screenshots live in the project's R2 store**, at unguessable URLs keyed by branch and commit, published only from a clean commit so each one shows a commit the reviewer can find. The "Evidence block" workflow writes them into the PR, embedding only URLs from that store: a Claude cloud session's GitHub access turns image lines in a PR body into broken text.

## What gets installed

| Path in the project | From |
| --- | --- |
| `.github/evidence/config.json` | [`templates/evidence/config.json`](templates/evidence/config.json), filled for the project |
| `.github/evidence/check_evidence.py` | [`templates/evidence/`](templates/evidence/), unchanged |
| `.github/evidence/publish_evidence.py`, `evidence_block.py` | the same folder, unchanged; `r2` store only |
| `.github/workflows/pr-evidence.yml` | [`templates/workflows/`](templates/workflows/), unchanged |
| `.github/workflows/evidence-block.yml` | the same folder, unchanged; `r2` store only |
| `.github/pull_request_template.md` | [`templates/pull_request_template.md`](templates/pull_request_template.md), merged into an existing template |
| A "Pull requests" section in the agent instructions | [`templates/agents-section.md`](templates/agents-section.md), filled for the project |
| The project's capture command | Built in the project's own stack, per [capture](references/capture.md) |

The scripts are standard-library Python, so they run on any GitHub runner and any development machine, whatever the project's stack. They live in the project, so an agent there needs nothing but the repository.

## Setup

Work on a new branch. Run the steps in order; each ends on its completion criterion. A project that already has `.github/evidence/config.json` was set up before: keep its config unless the user wants changes, and replace each installed script and workflow with the template, showing the difference first. A project with an earlier evidence gate or block workflow of its own gets this one in its place: carry its rules and store settings into the config, keep its capture command, and remove the old gate files so one check judges each PR.

1. **Survey the project.** Read the remote (`<owner>/<repo>`), the default branch, the stack, the test layout, the existing PR template, CI workflows, and the agent instruction files (`AGENTS.md`, `CLAUDE.md`). List each **surface** a reviewer would want to see: a web UI, a mobile or desktop app, an HTTP API, a CLI, a library. For each surface with a screen, find how to start it locally, sign in with development credentials, and load demo data.
   Done when you hold a table of surfaces with their source paths and capture route, the test file globs, and the start, sign-in and seed commands, each taken from a file you read.

2. **Write the config.** Fill `.github/evidence/config.json` from the template:
   - `rules.visual`: globs for the files whose change shows on screen (components, styles, pages, assets, storyboards). `*` also crosses folders. Empty when the project has no screen.
   - `rules.tests`: keep the defaults, which cover common layouts across stacks; add a glob when the project's tests live elsewhere.
   - `rules.exempt`: keep the defaults unless the project has other non-code paths.
   - `store`: `r2` when any surface has a screen, otherwise `none` (drop the `r2` block).
   - `r2`: ask the user for the bucket and public URL, proposing the ones their other projects use; one bucket serves every project. `keyPrefix` is `<owner>/<repo>`. Never write a credential value: the file holds variable names only.

   Done when every `rules.visual` glob matches at least one tracked file, and the `rules.tests` globs together match every test file the survey found. This prints each glob's match count, then how many files the test globs match together, to compare with the survey:
   ```bash
   git ls-files | python3 -c "import sys,fnmatch,json; r=json.load(open('.github/evidence/config.json'))['rules']; f=sys.stdin.read().split(); m=lambda x,gs: any(fnmatch.fnmatchcase(x,g) for g in gs); [print(sum(fnmatch.fnmatchcase(x,g) for x in f), k, g) for k in ('visual','tests') for g in r[k]]; print('tests:', sum(m(x,r['tests']) for x in f), 'files matched')"
   ```

3. **Install the gate.** Copy the scripts and workflows from the table above. Add the template's Evidence section, with its marker lines, to an existing PR template and keep its other sections; otherwise copy the template.
   Done when the local mode of the check fails on the untouched template and passes on a description with the evidence a visual change needs. Show both outputs:
   ```bash
   python3 .github/evidence/check_evidence.py --body .github/pull_request_template.md --files <a visual path>
   python3 .github/evidence/check_evidence.py --body <sample with an image> --files <a visual path>
   ```

4. **Build the capture.** For each surface with a screen, give the project one command that starts what it needs, signs in, loads demo data and writes a screenshot, following [capture](references/capture.md). Reuse what the project already has (an e2e suite, a screenshot script) before adding anything.
   Done when you ran it from a clean start, opened the image, and saw the intended screen with demo content: not a sign-in page, an error, or an empty state.

5. **Prove the store** (`r2` only). Run `python3 .github/evidence/publish_evidence.py --check`. With every variable present, commit, publish one capture, fetch it back, and preview the block locally. Fetch with `curl`: Cloudflare can refuse Python's default user agent with a 403 that says nothing about the object.
   ```bash
   python3 .github/evidence/publish_evidence.py <capture>.png > published.json
   curl -s -o fetched.png -w '%{http_code}\n' "$(python3 -c "import json; print(json.load(open('published.json'))['files'][0]['url'])")" && cmp fetched.png <capture>.png
   python3 .github/evidence/evidence_block.py --body .github/pull_request_template.md published.json
   ```
   Done when the URL returns HTTP 200 with the bytes of the local file and the preview places the image between the markers. When a variable is missing or the upload is refused, record each [store step](references/store.md) still pending instead.

6. **Write the agent instructions.** Add the filled [`agents-section.md`](templates/agents-section.md) to `AGENTS.md`, or to `CLAUDE.md` when that is the only file; with neither, create `AGENTS.md` and a `CLAUDE.md` that holds `@AGENTS.md`. Fill the Capture part with the command from step 4. For the `none` store, drop "Publish screenshots".
   Done when no `{{` placeholder is left in the section (`<...>` ones stay: an agent fills them per PR).

7. **Open the setup PR**, with its own Evidence section: the outputs from steps 3 to 5. It is the policy's first use, though neither workflow runs on it: both run from the default branch. Report what the user must still do, each marked done or pending:
   - Require the check. A repository admin adds `evidence` as a required status check for the default branch; with the user's go-ahead, run:
     ```bash
     gh api -X POST repos/<owner>/<repo>/rulesets --input - <<'EOF'
     {"name": "Require PR evidence", "target": "branch", "enforcement": "active",
      "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}},
      "rules": [{"type": "required_status_checks", "parameters": {"strict_required_status_checks_policy": false,
        "required_status_checks": [{"context": "evidence"}]}}]}
     EOF
     ```
   - The [store steps](references/store.md) still pending.
   - The first PR after the merge is the first real run of the `evidence` check and of the "Evidence block" workflow; watch it.

   Done when the PR is open and the list is reported.
