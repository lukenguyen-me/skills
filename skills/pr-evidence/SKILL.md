---
name: pr-evidence
description: Work with pull request evidence (screenshots, real output, a reproducing test) as you ask - collect it for one PR without adding anything to the repository, or set up a project so every PR must carry it. Invoked alone, it asks what you want.
disable-model-invocation: true
---

# PR evidence

**Evidence** shows a change working, from a real run. This skill knows what counts as evidence, how to capture it, and how to make a project require it. The user's prompt decides which of these to do; there is no default action.

## Start from the prompt

- **Only the skill's name, with no request:** ask the user what they want to do, and wait for the answer before you read or change the project. Offer choices that fit where they are, such as collecting evidence for the current branch's PR, reviewing the evidence on a PR, or setting up the project. Ask even when the conversation suggests the answer, and let it shape the choices.
- **Set up PR evidence** (or update, repair or replace an earlier setup): follow [setup](references/setup.md). It adds a required check, scripts, workflows and agent instructions to the project.
- **Any other request:** do what it asks and stop there, using the sections below. Collecting evidence is not a request to open or edit a PR; do that when the prompt says so.

Setup commits files and changes how a team merges. When a prompt could mean either setup or one PR's evidence, ask which.

## What counts

| Change | Evidence |
| --- | --- |
| Any change | A screenshot or recording, or the command and its real output in a fenced code block |
| Visual | At least one screenshot or recording; before and after for an existing screen |
| API or backend | The real request and response, in a fenced code block |
| Bug fix | A test that reproduces the bug, with its output failing before the fix and passing after |
| Docs only | None |

Prose alone never counts, nor do a template's hints. The author collects evidence in their own development environment, with development accounts and demo data; [capture](references/capture.md) says how for each surface. Read every image and output before you use it: it shows the intended state, and no secret or real customer data.

When something can't be captured, write `Not captured: <what> (<reason>)` in its place, add the other evidence you do have, and give the user the steps to capture it themselves. The line is honest, not a pass: a project's `evidence` check still asks for the screenshot.

## Collecting evidence for a PR

Look for `.github/evidence/config.json` first.

**Present: the project was set up.** Follow the "Pull requests" section of its agent instructions, which names its capture command, its screenshot store and its check.

**Absent: the repository stays as it is.** This is the usual case for a company repository, with the skill installed on the user's machine.

- **Commit nothing for the evidence.** Captures, throwaway scripts, configs and tools you install go in a temporary folder outside the repository. Check that `git status` reads the same after as before. A bug fix without a reproducing test gets one there too; show its output and tell the user, who decides whether it joins the PR.
- **Use the project's own PR template and conventions.** Put the evidence in the section it has for this (testing, screenshots, how it was verified), or in a `## Evidence` section when there is none.
- **Screenshots stay on the user's machine.** Give the user each file's path and its place in the description, marked `Screenshot to attach: <file name>`, for them to drag into the PR on GitHub. An image host or a bucket such as R2 serves files to anyone with the URL, so upload to one only when the user names it for this PR.
- **Keep the rest of an existing description** when you edit it. In a Claude cloud session, hand the user the section to paste when the description already holds images: that session's GitHub access turns image lines into broken text.

Done when each row of the table that applies to the diff has its evidence, its `Screenshot to attach` line or its `Not captured` line, and the user knows which files to attach.
