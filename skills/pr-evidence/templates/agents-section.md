## Pull requests

Every PR description needs a `## Evidence` section with real evidence from a run you did, before the PR is marked ready for review. The `evidence` check (`.github/workflows/pr-evidence.yml`, rules in `.github/evidence/config.json`) enforces it and must pass to merge. Check a description before opening the PR:

```bash
python3 .github/evidence/check_evidence.py --body <description.md> --base origin/{{DEFAULT_BRANCH}} [--title "<PR title>"]
```

### What counts

The check only sees that evidence is there. You answer for it being real: the PR's own code ran, through the app and its development services, and the output or screenshot is what came out. Test records are fine as input. Staged screens, edited images and output you wrote yourself are never evidence, even when the check passes.

Mock data is fine when the change is only visual; say in the evidence that the data is mocked. For anything functional (what the app returns, stores, sends or does) mocks are not accepted. A PR that is both needs a real run for its behaviour.

Pick what would look different if the change were broken; a PR of several types carries the evidence of each:

- **Visual change** (paths under `rules.visual`): screenshots or a recording. For an existing screen, capture `<surface>-before` from the base commit before you edit, and `<surface>-after` from your commit, with the same steps, so the PR shows them side by side.
- **API or backend change**: the real request and response, in a fenced code block; for a write, also the stored result read back.
- **Integration, webhook or background job**: a real call or event through the changed path (a provider's sandbox counts), and its effect on the receiving side.
- **Bug fix** (`fix:` title or `bug` label): a test that reproduces the bug, and its output failing before the fix and passing after.
- **Data migration or performance**: the affected rows or the same measurement, before and after.
- **Anything else**: the command you ran and its real output. A passing build or lint is not evidence.

### Capture

{{CAPTURE: the project's one-command capture for each surface, what it starts, how it signs in and loads test records, and the folder it writes to}}

### Open the PR

Open it as a **draft** with the template's Evidence section filled, and mark it ready for review once the evidence is in the description. The `evidence` check runs then.

If the real thing can't run or be captured, write `Not captured: <what> (<reason>)` in the Evidence section and give the other real evidence you have; never fill the gap with a mock. A visual change still needs an image to pass the check, so say what a person has to capture.

### Screenshots {{KEEP FOR store none}}

A person attaches them, because GitHub has no API to upload an image into a PR.

1. Commit and push, then capture from that clean commit.
2. In the Evidence section, write `Captured at <sha>`, then one line per file: `Screenshot to attach: <file name>`, before and after in order.
3. Give the user the PR link and the files: their paths when you run on the user's machine, otherwise the files themselves. They edit the description on GitHub, drag each file onto its line, and delete the line's text.
4. When every line is replaced by its image, the PR can be marked ready for review. Leave the description to the user from then on, or keep its image lines exactly as they are: a Claude cloud session's GitHub access turns them into broken text.

### Screenshots {{KEEP FOR store r2}}

1. Commit and push, then publish from that clean commit (needs {{R2_VARIABLES}}; `--check` reports which are set):
   ```bash
   python3 .github/evidence/publish_evidence.py {{CAPTURE_DIR}}/*.png > {{CAPTURE_DIR}}/published.json
   ```
2. With the draft PR open, run the "Evidence block" workflow, which writes the images into the Evidence section. Image lines written through a cloud session's GitHub access come out as broken text, so the workflow writes them:
   ```bash
   gh api -X POST repos/{{OWNER}}/{{REPO}}/actions/workflows/evidence-block.yml/dispatches -f ref={{DEFAULT_BRANCH}} -f "inputs[pr]=<number>" -f "inputs[published]=$(cat {{CAPTURE_DIR}}/published.json)"
   ```
3. When the body shows `Captured at <sha>`, mark the PR ready for review.
4. If publishing fails (missing credentials, network refused), give the user the files to attach by hand.
