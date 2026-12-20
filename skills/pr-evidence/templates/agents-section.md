## Pull requests

Every PR description needs a `## Evidence` section with real evidence from a run you did, before the PR is marked ready for review. The `evidence` check (`.github/workflows/pr-evidence.yml`, rules in `.github/evidence/config.json`) enforces it and must pass to merge. Check a description before opening the PR:

```bash
python3 .github/evidence/check_evidence.py --body <description.md> --base origin/{{DEFAULT_BRANCH}} [--title "<PR title>"]
```

### What counts

- **Visual change** (paths under `rules.visual`): screenshots or a recording. For an existing screen, capture `<surface>-before` from the base commit before you edit, and `<surface>-after` from your commit, with the same steps, so the PR shows them side by side.
- **API or backend change**: the real request and response, in a fenced code block.
- **Bug fix** (`fix:` title or `bug` label): a test that reproduces the bug, and its output failing before the fix and passing after.
- **Anything else**: the command you ran and its real output.

### Capture

{{CAPTURE: the project's one-command capture for each surface, what it starts, how it signs in and loads demo data, and the folder it writes to}}

### Publish screenshots

1. Commit and push, then publish from that clean commit (needs {{R2_VARIABLES}}; `--check` reports which are set):
   ```bash
   python3 .github/evidence/publish_evidence.py {{CAPTURE_DIR}}/*.png > {{CAPTURE_DIR}}/published.json
   ```
2. Open the PR as a **draft** with the template's Evidence section.
3. Run the "Evidence block" workflow, which writes the images into the Evidence section. Image lines written through a cloud session's GitHub access come out as broken text, so the workflow writes them:
   ```bash
   gh api -X POST repos/{{OWNER}}/{{REPO}}/actions/workflows/evidence-block.yml/dispatches -f ref={{DEFAULT_BRANCH}} -f "inputs[pr]=<number>" -f "inputs[published]=$(cat {{CAPTURE_DIR}}/published.json)"
   ```
4. When the body shows `Captured at <sha>`, mark the PR ready for review. The `evidence` check runs again then.

If screenshots can't be published (missing credentials, network refused), write `Not captured: <what> (<reason>)` in the Evidence section and give the other evidence you have.
