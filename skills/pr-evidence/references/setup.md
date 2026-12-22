# Setup

Sets up the **evidence policy** in the current project: every PR shows its change working, with [real](../SKILL.md#real) evidence, before it is ready for review, and a required check refuses it without any. The policy and its verification are the same in every project; what counts as a visual change, and how to capture one, comes from the project.

## The policy

These hold in every project this skill sets up. Change them only when the user asks.

- **A gate, not an instruction.** A required status check named `evidence` judges the PR description. An agent can lose an instruction as its context grows; it cannot merge past a red check, and the failure tells it what is missing.
- **The gate runs from the base branch.** `pull_request_target` runs the workflow and its script as they are on the default branch and never checks out PR code, so a PR cannot loosen the rule that judges it. It reads the live PR, so a re-run sees the current description.
- **Readiness.** A draft is skipped; the check applies once the PR is ready for review. Agents open drafts, add evidence, then mark them ready.
- **The gate sees that evidence is there; the author answers for it being real and [the right kind](../SKILL.md#the-right-kind).** A script can't tell a real screenshot from a staged one, so the agent instructions carry that rule. In the `## Evidence` section, the gate requires:

  | Change | Required |
  | --- | --- |
  | Any change | An image or recording, or a non-empty fenced code block |
  | Visual: a file under `rules.visual` | At least one image or recording |
  | Bug fix: `fix:` title or `bug` label | A changed test file, and a non-empty fenced code block |
  | Only `rules.exempt` files (docs) | Nothing: skipped |

- **The author collects the evidence** in its own development environment, where the app, devices and credentials are. CI captures nothing.
- **Each screenshot shows a commit the reviewer can find**: it is captured from a clean, pushed commit that the PR names.

## Where screenshots go

GitHub has no API to upload an image into a PR, so the project picks one of two **stores**. The gate accepts images from either.

| `store` | How a screenshot reaches the PR | Needs |
| --- | --- | --- |
| `none` | By hand: the agent captures it and lists it in the description, and a person drags the file into the PR on GitHub | Nothing |
| `r2` | By the agent: a script uploads it to the project's Cloudflare R2 bucket at an unguessable public URL, and the "Evidence block" workflow writes it into the PR | A bucket, a token and environment variables: see [store](store.md) |

## What gets installed

| Path in the project | From |
| --- | --- |
| `.github/evidence/config.json` | [`templates/evidence/config.json`](../templates/evidence/config.json), filled for the project |
| `.github/evidence/check_evidence.py` | [`templates/evidence/`](../templates/evidence/), unchanged |
| `.github/evidence/publish_evidence.py`, `evidence_block.py` | the same folder, unchanged; `r2` store only |
| `.github/workflows/pr-evidence.yml` | [`templates/workflows/`](../templates/workflows/), unchanged |
| `.github/workflows/evidence-block.yml` | the same folder, unchanged; `r2` store only |
| `.github/pull_request_template.md` | [`templates/pull_request_template.md`](../templates/pull_request_template.md), merged into an existing template |
| A "Pull requests" section in the agent instructions | [`templates/agents-section.md`](../templates/agents-section.md), filled for the project |
| The project's capture command | Built in the project's own stack, per [capture](capture.md) |

The scripts are standard-library Python, so they run on any GitHub runner and any development machine, whatever the project's stack. They live in the project, so an agent there needs nothing but the repository.

## Steps

Work on a new branch. Run the steps in order; each ends on its completion criterion. A project that already has `.github/evidence/config.json` was set up before: keep its config unless the user wants changes, and replace each installed script and workflow with the template, showing the difference first. A project with an earlier evidence gate or block workflow of its own gets this one in its place: carry its rules and store settings into the config, keep its capture command, and remove the old gate files so one check judges each PR.

1. **Survey the project.** Read the remote (`<owner>/<repo>`), the default branch, the stack, the test layout, the existing PR template, CI workflows, and the agent instruction files (`AGENTS.md`, `CLAUDE.md`). List each **surface** a reviewer would want to see: a web UI, a mobile or desktop app, an HTTP API, a CLI, a library. For each surface with a screen, find how to start it locally, sign in with development credentials, and load test records.
   Done when you hold a table of surfaces with their source paths and capture route, the test file globs, and the start, sign-in and seed commands, each taken from a file you read.

2. **Write the config.** Fill `.github/evidence/config.json` from the template:
   - `rules.visual`: globs for the files whose change shows on screen (components, styles, pages, assets, storyboards). `*` also crosses folders. Empty when the project has no screen.
   - `rules.tests`: keep the defaults, which cover common layouts across stacks; add a glob when the project's tests live elsewhere.
   - `rules.exempt`: keep the defaults unless the project has other non-code paths.
   - `store`: when a surface has a screen and the prompt does not name the store, ask the user which one from [where screenshots go](#where-screenshots-go), and say that anyone with an R2 URL can open the image. With no screen, `none`.
   - `r2`: for `none`, remove this block. For `r2`, ask the user for the bucket and public URL, proposing the ones their other projects use when you can see them; one bucket can serve several projects. `keyPrefix` is `<owner>/<repo>`. Never write a credential value: the file holds variable names only.

   Done when every `rules.visual` glob matches at least one tracked file, and the `rules.tests` globs together match every test file the survey found. This prints each glob's match count, then how many files the test globs match together, to compare with the survey:
   ```bash
   git ls-files | python3 -c "import sys,fnmatch,json; r=json.load(open('.github/evidence/config.json'))['rules']; f=sys.stdin.read().split(); m=lambda x,gs: any(fnmatch.fnmatchcase(x,g) for g in gs); [print(sum(fnmatch.fnmatchcase(x,g) for x in f), k, g) for k in ('visual','tests') for g in r[k]]; print('tests:', sum(m(x,r['tests']) for x in f), 'files matched')"
   ```

3. **Install the gate.** Copy the scripts and workflows from the table above. Add the template's Evidence section to an existing PR template and keep its other sections; otherwise copy the template. Its two `evidence:` marker lines are for the "Evidence block" workflow: keep them for `r2`, remove them for `none`.
   Done when the local mode of the check fails on the untouched template and passes on a description with the evidence a visual change needs. Show both outputs:
   ```bash
   python3 .github/evidence/check_evidence.py --body .github/pull_request_template.md --files <a visual path>
   python3 .github/evidence/check_evidence.py --body <sample with an image> --files <a visual path>
   ```

4. **Build the capture.** For each surface with a screen, give the project one command that starts what it needs, signs in, loads test records and writes a screenshot, following [capture](capture.md). Reuse what the project already has (an e2e suite, a screenshot script) before adding anything.
   Done when you ran it from a clean start, opened the image, and saw the intended screen with the test records: not a sign-in page, an error, or an empty state.

5. **Prove the store** (`r2` only). Run `python3 .github/evidence/publish_evidence.py --check`. With every variable present, commit, publish one capture, fetch it back, and preview the block locally. Fetch with `curl`: Cloudflare can refuse Python's default user agent with a 403 that says nothing about the object.
   ```bash
   python3 .github/evidence/publish_evidence.py <capture>.png > published.json
   curl -s -o fetched.png -w '%{http_code}\n' "$(python3 -c "import json; print(json.load(open('published.json'))['files'][0]['url'])")" && cmp fetched.png <capture>.png
   python3 .github/evidence/evidence_block.py --body .github/pull_request_template.md published.json
   ```
   Done when the URL returns HTTP 200 with the bytes of the local file and the preview places the image between the markers. When a variable is missing or the upload is refused, record each [store step](store.md) still pending instead.

6. **Write the agent instructions.** Add the filled [`agents-section.md`](../templates/agents-section.md) to `AGENTS.md`, or to `CLAUDE.md` when that is the only file; with neither, create `AGENTS.md` and a `CLAUDE.md` that holds `@AGENTS.md`. Fill the Capture part with the command from step 4. Of the two "Screenshots" parts, keep the one for the project's store and remove the `{{...}}` label from its heading; with no screen, remove both.
   Done when no `{{` placeholder is left in the section (`<...>` ones stay: an agent fills them per PR).

7. **Open the setup PR**, with its own Evidence section: the outputs from steps 3 to 5. It is the policy's first use, though the installed workflows do not run on it: they run from the default branch. Report what the user must still do, each marked done or pending:
   - Require the check. A repository admin adds `evidence` as a required status check for the default branch; with the user's go-ahead, run:
     ```bash
     gh api -X POST repos/<owner>/<repo>/rulesets --input - <<'EOF'
     {"name": "Require PR evidence", "target": "branch", "enforcement": "active",
      "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}},
      "rules": [{"type": "required_status_checks", "parameters": {"strict_required_status_checks_policy": false,
        "required_status_checks": [{"context": "evidence"}]}}]}
     EOF
     ```
   - For `r2`, the [store steps](store.md) still pending.
   - The first PR after the merge is the first real run of the `evidence` check and, for `r2`, of the "Evidence block" workflow; watch it.

   Done when the PR is open and the list is reported.
