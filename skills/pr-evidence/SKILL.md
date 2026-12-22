---
name: pr-evidence
description: Prove that a pull or merge request works with real evidence that fits the type of change (never staged or made up, and no mocks for a functional change), for one PR or MR, or set up a project so every PR must carry it. Invoked alone, it asks what you want.
disable-model-invocation: true
---

# PR evidence

**Evidence** is what the changed code itself showed when it ran. This skill gets the right evidence for the change: **real**, and of the kind that proves this type of change. "PR" covers a GitLab merge request (MR) too.

## Start from the prompt

There is no default action; the prompt decides.

- **Only the skill's name, with no request:** ask the user what they want to do, and wait for the answer before you read or change the project. Offer choices that fit where they are, such as collecting evidence for the current branch's PR, reviewing the evidence on a PR, or setting up the project. Ask even when the conversation suggests the answer, and let it shape the choices.
- **Set up PR evidence** (or update, repair or replace an earlier setup): follow [setup](references/setup.md). It adds a required check, scripts, workflows and agent instructions to the project.
- **Any other request:** do what it asks and stop there, using the sections below. Collecting evidence is not a request to open or edit a PR; do that when the prompt says so.

Setup commits files and changes how a team merges. When a prompt could mean either setup or one PR's evidence, ask which.

## Real

Each piece of evidence passes all four tests:

1. **The change ran.** The code is the PR's commit (the base commit for a "before"), not a copy of its logic, another branch, or a server that was already running something else.
2. **The app did the work.** For a functional change, the run goes in where a user or caller does (the page, the endpoint, the command) and through the app's own services in a development environment. Test records you create through the app, its seed or its database are inputs, and fine; a state that only the changed code should produce is reached by running it. Everything the app returns or shows from them is its own. A provider's sandbox or test mode is real; name it.
3. **It is copied, not written.** Output is pasted from the run together with its command, which works as pasted, with cuts marked `[...]`. Screenshots are as captured, apart from a visible box over something private.
4. **It would look different if the change were broken.**

**Mock data** depends on what the PR claims:

- **The change is only visual** (layout, style, wording): mock data is fine, because the claim is how it looks. The screen is still the changed UI, rendered by running it. Say in the evidence that its data is mocked; missing live data is not a gap here.
- **The change is functional** (what the app returns, stores, sends, calculates or does): mocks are not accepted. That covers a mocked or stubbed response, a mock mode or server, and a test whose mock stands in for the part that changed. Such tests can sit beside real evidence, labelled as mocked.
- **Both:** the look may use mock data; the behaviour still needs its own real run.

**Never evidence**, for any change: a screen drawn or staged outside the app, an edited image, or output typed from what should happen.

**A gap is reported, never filled.** When the real thing can't run or can't be captured (no credentials, a service out of reach, no browser), write `Not captured: <what> (<reason>)` where the evidence would go, add the real evidence you do have, and give the user the steps to capture the rest. In a project with the `evidence` check, that line does not pass for a screenshot.

Keep secrets and real customer data out. Open every image and read every output before you use it.

## The right kind

Start from what the PR claims, then pick what would prove it to a reviewer who doubts it.

| Change | Evidence |
| --- | --- |
| Visual | Screenshots of the running app, before and after for an existing screen; a recording for an animation. Mock data is fine |
| User flow or screen behaviour | A recording or screenshots of each step in the running app, on real responses |
| API or backend | The real request and full response; for a write, also the stored result read back |
| Integration, webhook or background job | A real call or event through the changed path, and its effect on the receiving side |
| Bug fix | A test that reproduces the bug, failing before the fix and passing after; for a bug seen on a screen, also the screen before and after |
| Data migration | The migration run on a development database, with the affected rows or schema before and after |
| Performance | The same measurement before and after, on the same machine and data, over several runs |
| CLI, library, config, refactor | The command, or a short script that calls the changed code, and its output; for a refactor, the same output before and after |
| Docs only | None |

A PR of several types carries the evidence of each. When no row fits, run the changed path the way its user or caller would, and show what happened. A passing build, lint or type check shows that the code compiles, not that the change works.

[Capture](references/capture.md) says how, for each surface.

## Collecting evidence for a PR

Look for `.github/evidence/config.json` first.

**Present: the project was set up.** Follow the "Pull requests" section of its agent instructions, which names its capture command, how screenshots reach the PR, and its check. The two sections above still apply.

**Absent: the repository stays as it is.** This is the usual case for a company repository, with the skill installed on the user's machine.

- **Commit nothing for the evidence.** Captures, throwaway scripts, configs and tools you install go in a temporary folder outside the repository. Check that `git status` reads the same after as before. A bug fix without a reproducing test gets one there too; show its output and tell the user, who decides whether it joins the PR.
- **Use the project's own PR template and conventions.** Put the evidence in the section it has for this (testing, screenshots, how it was verified), or in a `## Evidence` section when there is none.
- **Screenshots go only where the PR's own readers can see them.**
  - GitHub has no API to upload an image into a PR. Mark its place in the description `Screenshot to attach: <file name>`, and give the user each file's path to drag in.
  - GitLab has one. When the prompt has you open or edit the MR, run `glab api --method POST projects/:id/uploads --form "file=@<path>"` in the repository and put the `markdown` it returns in the description. In a private project, only people who can view the project can open the image, unless a maintainer turned that off. Without a signed-in `glab`, mark the place as for GitHub.
  - An image host or a bucket such as R2 serves files to anyone with the URL, so upload to one only when the user names it for this PR.
- **Keep the rest of an existing description** when you edit it. In a Claude cloud session, hand the user the section to paste when the description already holds images: that session's GitHub access turns image lines into broken text.

Done when each type of change in the diff has evidence that passes the four tests, or its `Not captured` line, and the user knows what is left for them: files to attach, and gaps.
