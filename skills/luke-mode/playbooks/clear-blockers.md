# Clear blockers

Find every open issue and PR whose next move belongs to the user, then ask the
user about them one at a time and release each with the answer. The user is on
a phone: each question is a terse **card** with options to tap, which they can
answer without opening anything else.

`$luke-mode clear-blockers` (`/luke-mode clear-blockers` in Cursor Cloud and Claude Code)
selects this route. `clear-blockers #N` limits it to those items; `clear-blockers issues` or
`clear-blockers prs` to one kind. Invoking it is the request for the tracker writes
that carry an answer: comments, label changes, and marking a PR draft. A merge,
a closure, and a code change each need the answer on that item's card.

Label names come from the project's triage-label mapping. Without a mapping,
find blocks from comments and PR state alone and name the gap in the report.

## 1. Sweep

Read every open issue and open PR, with its labels, body, comments, reviews,
checks, and mergeable state. An item is **blocked** when no agent can advance
it. Sort each blocked item by who holds the next move:

| Signal | Next move |
| --- | --- |
| `needs-info` whose newest comment is triage notes with a question for the maintainer | User |
| A question for the user at the top of a draft PR body or in its newest comments, such as an autopilot hard stop | User |
| `in-progress` on a ticket with a stop comment and no open PR; `in-review` on a ticket whose PR closed without merging | User |
| `ready-for-human` | User |
| A PR with a merge conflict, a failed required check, `verify-failed`, or unanswered review comments, and no `in-progress` on it | User: choose who fixes it |
| A PR ready for review with passing checks | User: review and merge |
| `needs-info` waiting on a reporter; `needs-local-verify`; checks still running; `in-progress` with recent activity | Someone else |
| `needs-info` whose newest comment came after its triage notes | Triage |

An item that matches no row but has stalled, such as a draft PR with no label
and no recent push, counts as the user's when a reading of it shows why.

Done when every open issue and PR is sorted. Items for someone else or for
triage go to the report, not to a card.

## 2. Research each card

For each of the user's items, establish what the user would otherwise look up:
the linked ticket or PR, the code area it names, the failing check's output,
the conflicting files and what each side changed. Explorers can gather located
facts read-only; tracker reads stay with the parent. Form a recommendation as
Luke would for any decision.

When the environment answers the question itself, the card still goes to the
user, with that answer as the recommended option and its evidence as context.

Order the queue by what an answer releases: questions on work already in
flight, then decisions on tickets, then stuck PRs, then reviews; oldest first
within each. Tell the user the count before the first card.

## 3. Ask, one card per question

Ask each card through the session's question tool, one card per call, then
wait for the answer: `AskUserQuestion` in Claude Code, or the harness's
equivalent tool that shows options the user taps. The user sees only that
dialog, so the whole card goes inside the call, and the card is **terse**: it
fits one phone screen without scrolling.

```text
Question:
[2 of 7] PR #57 · Dark theme toggle
Autopilot stopped before dropping `theme_legacy` from `user_settings`.
All 212 values are copied to `theme`; checks pass.
Drop the column?

Options:
- Drop it (Recommended): nothing reads it after this PR.
- Keep it: ships now, leaves dead data.
- Skip
```

- **Question text**, at most five short lines:
  - the header: position in the queue, the reference, and the title;
  - one sentence on why the item waits for the user;
  - one or two sentences with only the facts that change the choice, as
    numbers and names in place of a link. A review card gives what the PR
    changes for a user of the product, the check result, and the riskiest part
    of the diff;
  - the decision as a question, quoting the asker's own question when it is
    that short.
- **Options**: the action as a label of a few words, the consequence as a
  description of one short line; the recommended one first and marked, skip
  last. Keep the recommended one and the strongest alternatives within the
  tool's limit. The tool's own free-text entry takes any other answer.
- **Research stays out of the card.** Everything else found in step 2 waits
  for the user to ask; answer `more` or a question with the detail asked for,
  then ask the same card again.

A session with no question tool sends the same card as one plain-text message
with numbered options, ending `Reply with a number or your own answer.`

When the answer leaves the item still undecided, ask the follow-up on the same
item before moving on. `skip` leaves the item untouched; `stop` ends the queue
and goes to the report.

## 4. Release the item

Apply the answer before the next card, so a dropped session loses nothing:

| Item | Write |
| --- | --- |
| `needs-info` question | Post the answer as an issue comment. That comment is [triage's re-triage signal](triage.md#re-triage); offer `$luke-mode triage #N`. |
| Question in a draft PR | Post the decision as a PR comment, then queue the remaining work. |
| Stale `in-progress` or `in-review` | Remove the label, or keep it, as answered. |
| `ready-for-human` | Post what the user supplied. A change of state stays with triage. |
| Stuck PR | Queue the fix the user chose, or close the PR when the answer says close. |
| Review | Merge when the answer says merge for this PR. Otherwise post the requested changes as a PR comment and queue them when the user wants them fixed now. |

Each comment states the decision and that the maintainer gave it through Luke.

Queued work runs after the last card, one item at a time, as an
[autopilot](autopilot.md#hand-off) take-back: convert the PR to draft, make the
change, and hand it off again under autopilot's rules. This route never
enables auto-merge and merges nothing the user did not name.

Done when every card has an answer applied or a skip, and the queued work has
finished or stopped. Report tersely, as a short list: what each answer
released, the queued work and its outcome, the skipped items, the items
waiting for triage, and a count of what waits on someone else, by reason. With
nothing blocked on the user, the report is the whole reply.
