# Triage

Move issues, and external PRs when the tracker config includes them, through
Matt's triage states. Matt's installed `triage` owns the procedure: roles,
transitions, label mapping, the disclaimer, agent briefs, and `.out-of-scope/`.
Luke adds codebase evidence, delegation, the
[stop rules](#apply-the-outcome), and the hand-off to delivery.

`$luke-mode triage <request>` (`/luke-mode triage` in Cursor Cloud and Claude
Code), or the native `triage` selected alongside Luke, explicitly invokes it.
A question about an issue that does not name triage routes to Explore; offer
`$luke-mode triage <ref>` as the next action.

1. Resolve the installed `triage` through [composition](../references/composition.md),
   with its resources, the tracker config, and the triage-label mapping. A
   missing skill or mapping leaves triage pending; point to `$luke-mode setup`.
   Follow its instructions for the rest of the run, except where this playbook
   replaces its waits for direction.
2. When gathering context, assess blast radius in the code area the item names:
   affected modules, callers, interfaces. For several items, Explorers can gather
   each item's located facts read-only; tracker reads and writes stay with
   the parent.
3. Verify the claim to [Fix](fix.md)'s evidence standard: a repro that detects
   the reported symptom, or for a PR, the relevant checks run on its diff.
   Report the commands and output. A check that cannot run is a gap, and the
   claim stays unconfirmed. Triage changes no application code; a confirmed bug
   stays for Fix.
4. Apply the outcome as below. `.out-of-scope/`, glossary, and ADR edits are
   workspace changes and appear in the report.
5. For each item that reaches `ready-for-agent`, offer `$luke-mode fix <ref>`
   for a bug, `$luke-mode implement <ref>` for an enhancement, or
   `$luke-mode autopilot issue <ref>` for either as the next action. The
   brief is that run's input; triage ends before it starts.

## Apply the outcome

Invoking triage is the request for its tracker writes. Luke applies the
outcome without waiting for direction: state and category labels, agent
briefs, and `needs-info` triage notes. It waits for the maintainer
only before a `wontfix` closure: present the recommendation and the closing
comment, then close after their direction.

An open product or architecture decision that blocks the outcome does not wait
in the session. Move the item to `needs-info` and post the installed skill's
needs-info triage notes, with the decision as the question. Address the
question to the reporter or the maintainer, whoever owns the answer. Grill only
when the request asks for it; the questions grilling would ask go into the
triage notes instead.

A maintainer's explicit direction in the request, such as `Move #42 to
ready-for-agent`, overrides the recommendation, as the installed skill's quick
override describes.

## Re-triage

A `needs-info` item goes back through triage when its newest comment came after
its last triage notes, from anyone. An item whose newest comment is a triage
comment (it starts with the triage disclaimer) is still waiting; leave it. A
scheduled or bulk run finds the items to re-triage by this signal.

## Ready signal

`ready-for-agent` is the only ready signal, and it names no runtime: any
agent, local or cloud, picks the item up, and an autopilot dispatcher picks
up every item that carries it. What an agent's runtime cannot run, such as an
iOS build on a Linux worker, is that run's hand-over
([runtime reach](autopilot.md#runtime-reach)), so it does not hold an item
back from `ready-for-agent`. The brief names the hardware, account, or manual
step the work needs, when it needs one, so the run plans around it.

Done when each triaged item carries the roles the installed skill requires, and
every closure followed the maintainer's direction. Report, per item, the role
changes, the verification evidence or gap, and the next action. A read-only
request, such as showing what needs attention, ends with the buckets.
