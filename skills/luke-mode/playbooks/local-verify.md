# Local verify

Check an agent's PR on the user's own machine, for what the agent's runtime
could not run: the local build, app flows on real devices and simulators, and
the checks and captures the PR names as unrun or `Not captured`. A pass hands the PR to human review,
and only when every planned capture is published; a fail sends it back to the fixer, or, with `--fix`, is fixed on this machine.
Local verify never merges.

`$luke-mode local-verify [#N] [--fix]` (`/luke-mode local-verify` in Cursor
Cloud and Claude Code) selects this route. With `#N`, it checks that PR only.
With no argument, it works through every open PR labeled `needs-local-verify`,
oldest first, one at a time. With `--fix`, a failed check is corrected here,
as in [Fix locally](#fix-locally); without it, the run changes no code and
pushes nothing, except one [evidence-only commit](#evidence-only-commit) that
closes a `Not captured` line. Invoking it is the request for its PR comments,
label changes, and marking PRs ready; `--fix` adds the commits and pushes to
the PR's branch, and an evidence-only commit adds its own push.

## Project facts

The playbook names no project. Read these from the project instructions
(`AGENTS.md`, `CLAUDE.md`) and the docs they reference, such as `docs/agents/`:

- **Labels**: the triage-label mapping names `in-progress`,
  `needs-local-verify`, and `verify-failed`. A missing mapping leaves the queue
  pending; point to `$luke-mode setup`. `--fix` and an evidence-only commit
  claim the PR with `in-progress`; a mapping without it leaves the claim to the
  comment, as a gap.
- **Local-check paths**: the changed paths that need a local check, such as an
  app directory. A project that names none has no PR for this route.
- **Local build**: the build or test command that needs this machine.
- **Verification skill**: the project's app verification skill and its feature
  map. Resolve it through [composition](../references/composition.md); without
  one, use the project's documented checks under its fallback rules.
- **Evidence run**: the project's step that starts its screenshot workflow
  after a pushed fix, when it has one.

## Check one PR

1. Record the PR's head commit, its changed files, and its body. Check out the
   head in a temporary worktree, so the user's checkout stays as it is:
   `git fetch origin pull/<N>/head` then `git worktree add --detach <tmp> FETCH_HEAD`.
   With `--fix`, check out the PR's head branch instead, so a fix pushes to
   the PR: `git fetch origin <head-branch>` then
   `git worktree add --track -b <head-branch> <tmp> origin/<head-branch>`
   (`git worktree add <tmp> <head-branch>` when the branch already exists
   locally). A head branch in a fork cannot be pushed from here; check that PR
   as if `--fix` were absent and say so.
2. Plan the checks, scoped to the diff:
   - the local build;
   - each verification-skill flow the change affects, on each local surface
     the change touches (phone, tablet, desktop), on a
     [shared device](../references/evidence.md#shared-devices), in the pool's
     order. A change that alters no flow and no shown screen, such as logic,
     analytics, or storage, runs no flows;
   - every check the PR body names as unrun in its author's runtime;
   - every `Not captured` line in the PR body, as a gap to close. Narrow a
     line whose command runs a whole suite to the flows the change affects;
     close a line the change cannot reach as not applicable, with the reason
     in the result comment. A line for a surface that exists on the base is a
     pair: capture its before state from the PR's merge base, in a second
     temporary worktree, on the same device. The author's capture recipe may
     exist only on the PR head: run its command in the base worktree with the
     recipe files copied in, uncommitted, and delete them after.

   A **regression pass**, every flow the verification skill has, runs only
   when the user asks for one, such as before a release.
3. Verifier runs the checks and captures evidence as in
   [PR evidence](../references/evidence.md): inspect and shrink each capture.
   Record each device's name and OS version.
4. A step that needs real hardware handling, such as stylus ink or a camera
   pointed at an object, goes to the human. Name the device, the exact steps,
   and what to look for, then record their answer as that step's result.
5. Publish the captures with
   `python3 <luke-mode>/scripts/publish_evidence.py <files> --ref <head-branch> --commit <checked-commit>`
   (`<luke-mode>` is this skill's directory). It publishes to the project's
   store and refuses a worktree that is not clean at the checked commit.
6. Before any label write, check that the PR head is still the recorded commit.
   When it moved, report the result for the checked commit and check the new
   head instead.
   After an evidence-only commit or a pushed fix, the recorded commit is the
   pushed commit.
7. Write the result to the PR, as below. Then remove the worktree, release
   every claimed device, and restore the settings the run changed.

A check that cannot run, such as a missing toolchain, no device for a surface,
or a hardware step the human skips, is a gap, not a pass. A capture that still
cannot be made is a gap too. Leave the PR's labels and draft state unchanged,
report the gap, and move to the next PR. Local verify does not offer the human
a pass with the gap named.

## Result

**Pass.** A pass needs every planned capture and every `Not captured` line
published in the PR body's evidence block, as before and after pairs for an
existing surface. Edit the PR body as in
[Write the block](../references/evidence.md#write-the-block): replace each
`Not captured` line with its published capture. Then post one PR comment that
names the checked commit, each device or simulator with its OS version, what
was checked on it, and the published evidence. Then remove `needs-local-verify`
(and `in-progress`, when the run claimed the PR) and mark the PR ready for
review.

**Fail.** With `--fix`, go to [Fix locally](#fix-locally). Otherwise post one
PR comment with the checked commit, the device and OS version, the steps, what
failed, and screenshots. Swap `needs-local-verify` for `verify-failed` and keep
the draft. End the comment with the hand-back: the fixer adds
`needs-local-verify` again after pushing the fix. After a pushed fix that
changes a shown screen, the fixer starts the project's evidence run first.
When the failure fits the [fix bound](#fix-locally), offer
`$luke-mode local-verify #N --fix` as the next action in the handoff; the user
decides, so the queue keeps moving.

```markdown
## Local verification: failed at 3f2a91c

iPhone 15 (iOS 18.2), physical:

1. Open a note and draw with the pen tool.
2. Undo the last stroke.

Expected: the stroke disappears. Actual: the whole page clears.

![Page after undo](<url>)

After pushing a fix, add `needs-local-verify` again.
```

## Evidence-only commit

A `Not captured` line can stay open because the capture was never written to
keep its image, such as a UI test journey that passes but keeps no screenshot.
Without `--fix`, local verify may close that line with a change to test or
capture code only: no app or product code, and no weakened or removed
assertion. The change is one commit of its own, on the PR's head branch.

1. Claim the PR before the first edit, as in
   [Fix locally](#fix-locally) step 1. A PR that already carries
   `in-progress` belongs to another session: stop and report.
2. Check out the head branch, not a detached head, as step 1 of
   [Check one PR](#check-one-pr) does with `--fix`. A head branch in a fork
   cannot be pushed from here: the capture is a gap.
3. Make the change and commit it in the project's commit style. Rerun only the
   checks the commit touches, including the capture run.
4. Push the branch. Publish the captures with `publish_evidence.py --ref
   <head-branch> --commit <evidence-commit>` and edit the PR body as in
   [Pass](#result). The checked commit is now the evidence commit; name it in
   the comment.

A change that needs more than this is a fix: without `--fix`, the capture
stays a gap.

## Fix locally

With `--fix`, a failed check is this run's defect to correct on the PR's
branch, when it fits the bound:

- it corrects this PR's change against this PR's acceptance criteria, in the
  files the PR touches or their direct callers;
- it adds no behavior the PR did not set out to add, and settles no product or
  architecture question;
- none of autopilot's [hard stops](autopilot.md#hard-stops) applies.

A failure outside the bound takes the Fail result above, with the diagnosis so
far in the comment: the next fixer starts from it.

1. Claim the PR before the first edit: swap `needs-local-verify` (or
   `verify-failed`) for `in-progress` on the PR, and post one comment naming
   the checked commit and the failure. The label tells a dispatcher and any
   session watching the PR that an agent owns it again; a PR that
   already carries it belongs to another session, so stop and report. The
   ticket keeps `in-review`: a PR for it is still open.
2. Run [Fix](fix.md) in the worktree. The failed step is the repro; Coding
   edits, Verifier reruns the required checks the fix touches. Commit on the PR's
   branch in the project's commit style; the branch keeps its name.
3. Rerun the failed step, plus each planned check whose inputs the fix
   changed, on the devices the first pass used. A fix in one platform's code
   reruns that platform's build and the failed flows; a fix in shared code
   also reruns the shared tests and the flows that use it. Checks the fix
   cannot reach keep their first-pass result. A step that fails again goes
   back to step 2.
   A fix that outgrows the bound stops here: reset the worktree to the PR
   head, swap `in-progress` for `verify-failed`, and post the Fail result
   with the diagnosis.
4. Push the branch. Publish the new captures with `publish_evidence.py --ref
   <head-branch> --commit <fix-commit>` and edit the PR body: replace each `Not captured` line the
   run captured with its before and after pair (the after image alone for a
   surface the PR introduces), and add a `## Local fixes` section, after
   `## Decisions taken` when present, with one line per fix: what failed, on
   which device, and the fix commit. After a pushed fix that changes a shown
   screen, start the project's evidence run and wait for it to end before the
   PR goes back to `needs-local-verify` or ready for review.
5. Check that the head is still the pushed commit, then post the comment
   below, remove `in-progress`, and mark the PR ready for review. The
   local run already ran the checks the change and the fix reach, so ready
   does not wait for CI on the new head; name CI's state at the time
   in the comment.

```markdown
## Local verification: fixed at 8d41c2e

Failed at 3f2a91c: undo cleared the whole page (iPhone 15, iOS 18.2).
Fix: 8d41c2e scopes the undo stack to the current stroke.

iPhone 15 (iOS 18.2), physical: pen tool, undo, redo. The other strokes stay.

![Page after undo](<url>)

CI on 8d41c2e: running when this was posted.
```

Without `--fix`, local verify never edits code or pushes commits, except an
[evidence-only commit](#evidence-only-commit). On any run, it never merges or
enables auto-merge.

Done when each PR in scope has a pass, fixed, or fail comment and its labels
match, or a reported gap with its labels unchanged. Report, per PR, the result,
the devices used, the fix commits, and any gap.
