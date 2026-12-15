# PR evidence

The reviewer of a PR Luke opens sees only the diff and the PR body. Evidence
lets them judge the outcome without checking out and running the branch: show
the change working, before and after.

## Plan the evidence

Classify each surface the change touches. Plan one capture per affected screen,
state, viewport, and theme.

| Changed surface | Evidence | Before |
| --- | --- | --- |
| Visual UI: layout, style, copy, a new screen | Screenshots | Base build, same screen and state |
| Interaction: flow, navigation, animation, gesture | Recording, published as a GIF | Base recording when the flow exists |
| CLI or terminal output | Output in a code block | Same command on the base |
| API, data, or backend behavior | Request and response, or the test that fails then passes | The failing run |
| Refactor of a UI | Screenshots plus a pixel diff showing no change | Base screenshots |
| No observable surface | Check and test results | None |

A change to a surface that exists on the base (a fix, a restyle, a changed
flow, a refactor) is shown as a **pair**: before and after, captured from the
same recipe and published together, so the reviewer compares them side by side.
Only a surface the PR introduces stands alone: a new screen has no before
state, so show its after state and the entry point that leads to it. A pair
whose before was not captured is a gap, named as for any missing capture.
Responsive or theme changes add a phone viewport or dark theme to the plan.

## Capture the before state first

The before state exists only until the first edit. Capture it from the base
before changing code. When edits already exist (a resumed run, a whole-spec run
from its pinned SHA), build the base in a temporary worktree
(`git worktree add <tmp> <base-sha>`), run it on a free port or the
[shared device](#shared-devices), capture, and remove the worktree.

Write down a capture recipe: URL or deep link, account and seed data, viewport
or device, theme, and the steps that reach the state. The after capture replays
the same recipe, so the pair differs only by the change. Keep captures in a
temporary directory outside the repository (`EV=$(mktemp -d)`); they are never
committed to the PR branch.

## Capture routes

Capture commands do not navigate. Reach the state first through a URL, deep
link, launch argument, test hook, or scripted steps. Read the project's
instructions for starting the app, seeding data, and signing in. Use fixtures
and demo accounts; real user data stays out of evidence.

**Web: `agent-browser`.** Run `agent-browser <command> --help` for options.

```sh
agent-browser open http://localhost:3000/settings
agent-browser set viewport 1280 800              # phone: set viewport 390 844
agent-browser screenshot "$EV/settings-after.png"   # --full for the whole page
agent-browser diff screenshot --baseline "$EV/settings-before.png" -o "$EV/settings-diff.png"
agent-browser record start "$EV/checkout.webm" --cursor   # drive the flow, then:
agent-browser record stop
agent-browser close
```

Pass `--color-scheme dark` for dark theme. Recording needs `ffmpeg`.

**iOS device or Simulator.** Pick a [shared device](#shared-devices), then
build and install with the project's scheme or scripts. Address the device by
UDID: `booted` is ambiguous while another run has a device booted.
`<luke-mode>` is this skill's directory.

```sh
DEV=$(python3 <luke-mode>/scripts/device_pick.py pick --platform ios --minutes 30 --label <task>)
```

The `picked` line on stderr says whether `$DEV` is a device or a simulator. A
physical device builds with `-destination "id=$DEV"` and the project's
development signing team; a signing or install failure releases it and picks
again with `--device` naming the next candidate from `device_pick.py list`.
Drive it with `devicectl`:

```sh
xcrun devicectl device install app --device "$DEV" <build-dir>/MyApp.app
xcrun devicectl device simulate statusBar preset screenshot --device "$DEV"
xcrun devicectl device process launch --device "$DEV" --terminate-existing --payload-url 'myapp://settings' <bundle-id>
xcrun devicectl device capture screenshot --device "$DEV" --destination "$EV/settings-after.png"
xcrun devicectl device capture screen-record --device "$DEV" --duration 15 --destination "$EV/flow.mp4"
xcrun devicectl device simulate statusBar clear --device "$DEV"
python3 <luke-mode>/scripts/device_claim.py release "$DEV"
```

Dark theme is `xcrun devicectl device settings appearance --device "$DEV" --mode dark`;
read the current setting first with `device info appearance` and set it back.
A device that reports status bar override or screen recording as unsupported
(iOS 18 does) still takes screenshots. There, record a flow as one screenshot per
step and join them into the GIF (`ffmpeg -framerate 1 -i step-%02d.png ...`),
or record it on a simulator when the motion itself is the change.

A simulator boots and runs through `simctl`:

```sh
xcrun simctl boot "$DEV"   # skip when it is already booted
xcrun simctl status_bar "$DEV" override --time 9:41 --batteryState charged --batteryLevel 100
xcrun simctl openurl "$DEV" 'myapp://settings'
xcrun simctl io "$DEV" screenshot "$EV/settings-after.png"
xcrun simctl io "$DEV" recordVideo --codec h264 "$EV/flow.mp4"   # stop with SIGINT
python3 <luke-mode>/scripts/device_claim.py release "$DEV"
```

**Android device or emulator.** Pick a [shared device](#shared-devices): a
connected device comes as its adb serial, an AVD as its name. A picked AVD
starts unless it already runs. Pass the serial to every `adb` call with `-s`;
the same commands drive a phone and an emulator.

```sh
DEV=$(python3 <luke-mode>/scripts/device_pick.py pick --platform android --minutes 30 --label <task>)
emulator -avd "$DEV" &   # an AVD only; skip when it is already running
S="$DEV"   # a device; for an AVD, its emulator-NNNN serial from `adb devices` (the pick's --json `serial` while it runs)
adb -s "$S" shell settings put global sysui_demo_allowed 1
adb -s "$S" shell am broadcast -a com.android.systemui.demo -e command clock -e hhmm 0941
adb -s "$S" shell am start -a android.intent.action.VIEW -d 'myapp://settings'
adb -s "$S" exec-out screencap -p > "$EV/settings-after.png"
adb -s "$S" shell screenrecord --time-limit 15 /sdcard/flow.mp4 && adb -s "$S" pull /sdcard/flow.mp4 "$EV/"
adb -s "$S" shell am broadcast -a com.android.systemui.demo -e command exit
python3 <luke-mode>/scripts/device_claim.py release "$DEV"
```

Some vendor builds ignore demo mode; check the status bar in the capture.

**Other surfaces.** Use the project's UI automation for desktop apps, or
`screencapture -l <window-id>` on macOS. Capture terminal output as text.

A missing tool, device, or credential makes that capture a gap; record the
reason and continue with the remaining plan. The gap does not end the work:
[prepare the capture](#prepare-a-capture-this-runtime-cannot-take) for the
machine that can take it.

### Prepare a capture this runtime cannot take

Write the capture's recipe as runnable code in the project's capture harness,
so the capturing machine only runs it. The harness is what the project already
has: a UI test journey that keeps its screenshots when it passes (on Apple
platforms, an `XCTAttachment` with `lifetime = .keepAlways`), a screenshot
test, or a capture script. Check the recipe with what this runtime can run,
such as a build of the test target.

For a pair, the recipe also produces the before capture on the base: it takes
the capture before the assertion that the base fails, so the run on the base
still keeps its image. A project with no harness that can produce the capture
has nothing to prepare; the gap says so in its reason.

## Shared devices

Physical devices, simulators, and emulators are machine-global: every project
and worktree on the machine draws from one device pool, in one order:

1. Android device
2. iOS device
3. iOS simulator
4. Android emulator

A physical device runs the app on its own hardware, so the Mac spends no
memory or CPU on a simulator, and the run sees real performance, camera, and
sensors; an Android emulator costs the Mac more than an iOS simulator. A task
that names its platform (an iOS change, an Android screen, a `simctl`-only
hook, a before and after pair on the device of the first capture) keeps that
order within the platform. Any other task takes the first free device in the
whole order.

[`device_pick.py`](../scripts/device_pick.py) owns the order; prose and
project scripts point at it instead of restating it. Captures, verification,
and the scripts a task writes reuse the pool through it:

1. `device_pick.py pick [--platform ios|android] [--form-factor phone|tablet]
   [--min-ios X] [--min-sdk N] --label <task>` lists the devices, drops the
   ones that cannot run (the skip list, claimed by another run, locked,
   unauthorized, below the minimum OS), claims the first free one in order,
   and prints its identifier (`--json` adds platform, kind, name, OS, and
   serial). `hold ... -- <command>` claims for one command and passes
   `DEVICE_CLAIM`, `DEVICE_PLATFORM`, `DEVICE_KIND`, and `DEVICE_SERIAL` to it;
   `pick --minutes N` then `device_claim.py release` spans several commands.
   `list` shows the whole order with why each device was passed over.
2. A claimed device is passed over, never waited for: the next free device in
   the order is taken. `--wait-minutes N` waits only when every candidate is
   claimed or excluded. The pass-over lines on stderr go in the report, so a
   fall from a device to a simulator is never silent.
3. A plan that needs one model, screen size, or OS names it with
   `--device <id|name>`, `--form-factor`, `--min-ios`, or `--min-sdk`;
   otherwise every device of the form factor is a candidate (any iPad for an
   iPad app, any phone for a phone app). The skip list
   (`device_claim.py list` shows it; setup maintains it) wins over `--device`.
4. A physical device keeps its pairing, Developer Mode, accounts, and other
   apps across runs. Reset only the app under test:
   `xcrun devicectl device uninstall app --device <device> <bundle-id>`, or `adb -s <serial> shell pm clear <package>`. Restore every setting the run
   changed (status bar, appearance, demo mode) before release. Device-wide
   reset stays with the user: `devicectl device settings reset` erases the
   whole device and its pairing, so leave it unrun.
5. For a clean simulator or emulator, erase the claimed device:
   `xcrun simctl shutdown <device>` then `xcrun simctl erase <device>`, or
   `emulator -avd <name> -wipe-data`.
6. Name a simulator or emulator on purpose (`--platform` with a `--device`, or
   `--form-factor` and `--min-ios` that no device meets) when the plan needs
   what no physical device gives: a model, screen size, or OS version none of
   them has, a device-wide clean state, or a `simctl`-only hook (`simctl push`,
   `simctl privacy`).
7. Create a simulator or emulator only when no listed device fits the plan; a
   busy pool is a reason to wait. Name it after its device type and runtime
   (`iPhone 16 Pro`, `Pixel_8_API_35`), never after the project, and delete it when the task ends
   (`xcrun simctl delete <device>`, `avdmanager delete avd -n <name>`).
8. Scripts and project docs resolve the device at run time through
   `device_pick.py` (`hold`, or `pick --pid` with the script's own process,
   or `import` of `pick_device`), pass their platform, form factor, and
   minimum OS as its filters, and accept a name or identifier as an override
   (for example `--device`), so the claim ends when the script does and the
   order lives in one place. A hardcoded UDID exists on one machine only.
9. Install a runtime only when no installed runtime covers the targeted
   platform generation; each iOS runtime takes about 8 GB. Report unused
   runtimes to the user as cleanup; removing one affects every project.

One run drives a device at a time; parallel runs each claim their own. Pin a
device only when the evidence compares runs: a before and after pair, or a
rerun against a baseline, replays on the device the first capture used, so
claim that device by its identifier and wait for it. Each booted simulator or
emulator takes a few GB of memory: boot another one only while the machine has
the memory free.

## Inspect every capture

Look at each image and GIF yourself before it leaves the machine:

- **Correct**: it shows the planned state, and the after state meets the
  acceptance criteria. A capture that reveals a defect sends you back to the
  work.
- **Comparable**: the pair differs only by the change. Review every changed
  region in the pixel diff and explain or fix each unintended one.
- **Safe**: published evidence is permanent, and in an `r2` store anyone with
  the URL can open it. It shows no secrets, tokens, personal data, or private
  URLs. Recapture with fixture data.

## Shrink

Published evidence stays forever, so keep each file small:

- Screenshots: PNG with the longest side at most 1600 px: `sips -Z 1600 <file>`
  on macOS, `mogrify -resize '1600x1600>' <file>` (ImageMagick) on Linux. Both
  resize in place, keep the aspect ratio, and never enlarge.
- Recordings: at most 15 seconds. Convert to a GIF so it plays inline:

  ```sh
  ffmpeg -i flow.webm -vf "fps=10,scale=720:-1:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse" -loop 0 flow.gif
  ```

  Keep each GIF under 5 MB by trimming, lowering `fps`, or narrowing `scale`.
  Publish the source video too when motion detail matters; it shows as a link.

## Publish

GitHub has no API to upload images to a PR. After pushing the PR branch, run
the bundled script from the project repository (`<luke-mode>` is this skill's
installation directory). It publishes to the store that the project file
`docs/agents/evidence.md` names; [setup](../playbooks/setup.md#set-up-the-pr-evidence-store)
writes that file.

| `store` | Where the files go | Who can open them |
| --- | --- | --- |
| `git-ref`, or no project file | The hidden ref `refs/evidence/<branch>`. Clones skip hidden refs, so evidence never weighs on the repository's users. | People who can read the repository |
| `r2` | The project's bucket, at `<key-prefix>/<branch>/<head sha>/<random>/<name>` | Anyone with the URL; the random part makes it unguessable |
| `none` | Nowhere: the project has no visual surface | Nobody |

Record the commit the captures show (`git rev-parse HEAD` when you take the
after captures) and pass it with `--commit`. Publish both halves of every pair
in the same call:

```sh
python3 <luke-mode>/scripts/publish_evidence.py --commit <sha> "$EV/settings-before.png" "$EV/settings-after.png" > "$EV/published.json"
```

`--commit` refuses a dirty tree, and a HEAD that is not that commit; capture
again from the commit you publish. The `r2` store requires it. The script
prints JSON: `head`, the commit the captures show, and each file's `name` and
`url`. Every publish writes new paths, so earlier links keep working after
later pushes. Name the halves of a pair `<surface>-before[-<variant>]` and
`<surface>-after[-<variant>]`, such as `settings-before-dark.png` and
`settings-after-dark.png`, so the block pairs them; the `r2` store takes
letters, digits, dots, dashes, and underscores only. The script refuses files
over 10 MB. Images and GIFs show inline; a video shows as a link only.
Credential values never reach its output: an error names the missing variable
or the HTTP status. For a `git-ref` remote outside github.com, it stops; report
the local capture paths in the handoff and in the PR body's gaps.

### Write the block

The images go in the PR body between two marker lines,
`<!-- luke-mode-evidence:start -->` and `<!-- luke-mode-evidence:end -->`.
[`evidence_block.py`](../scripts/evidence_block.py) renders the block from
the publish JSON: it names the head commit, puts each pair in one Before and
After row, shows other images alone, and links videos. Read the current body
first, through `gh pr view --json body -q .body` or the harness's GitHub tool,
then write back what the script prints:

```sh
python3 <luke-mode>/scripts/evidence_block.py "$EV/published.json" --body "$EV/body.md" > "$EV/new-body.md"
```

It replaces only the marked block and keeps the rest of the body unchanged.
When the markers are absent, it puts the block under `## Evidence`, or at the
end. Pass every publish JSON of the run in one call; captures of different
commits are refused. A project workflow that has its own marker name passes it
with `--marker <name>`.

### Claude cloud session

The remote is github.com, but the session's git proxy accepts branch pushes
only: the push to `refs/evidence/<branch>` fails with HTTP 403, and the REST git
data API is refused too. Take the first route that applies:

1. **The project's store.** When `docs/agents/evidence.md` sets `store: r2`,
   publish from the session. `publish_evidence.py --check` reports whether
   each credential variable is set, never its value. A missing variable, or
   an upload the network policy refuses, makes each capture a gap that names
   the reason. Then [dispatch the block workflow](#dispatch-the-block-workflow).
2. **The project's GitHub Actions workflow.** When the project has one, it
   publishes instead; see below.
3. **Gaps.** Otherwise publish nothing: committing the captures to a branch
   would carry them into every clone. Name each planned capture as
   `Not captured: <what> (<reason>). Produced by: <command>`.

#### Dispatch the block workflow

The session's GitHub tool rewrites image lines in a PR body: it drops the `!`
and wraps the URL in backticks, so GitHub shows a link, not the image. A
session therefore never writes the block itself. The project's
`.github/workflows/luke-mode-evidence-block.yml`, which setup installs from
[the template](../templates/luke-mode-evidence-block.yml), writes it. The
workflow builds nothing and captures nothing; it runs `evidence_block.py` with
`--allow-url-prefix` set to the project's `public-url`, so it embeds images
from the project's store only.

1. Open the PR first, with the empty marker block in the Evidence section.
2. Dispatch the workflow through the harness's GitHub tool:
   `actions_run_trigger` with `method: run_workflow`,
   `workflow_id: luke-mode-evidence-block.yml`, `ref` the default branch, and
   the inputs `pr`, the PR number, and `published`, the publish JSON as one
   string.
3. When the run finishes, read the PR body back. The block is done when it
   names the head commit. Do not write the body again until then, and keep
   the block unchanged in every later edit: the tool rewrites image lines in
   any body it writes.

A failed or refused run makes each capture a gap that names the reason. When
the project has no block workflow, or it is not on the default branch yet,
report each capture's public URL in the handoff and name the missing workflow
as the gap.

#### Capture workflow

A workflow on pushes to the session's branches (`claude/**`) with
`contents: write` and `pull-requests: write`:

1. Checks out the branch, sets up the app's toolchain, and replays the capture
   recipes headlessly (a web server with `agent-browser`, Robolectric or
   another JVM screenshot test for Android). For every pair it also replays
   the recipe on the base, in a worktree at
   `git merge-base origin/<base-branch> HEAD` (check out with full history,
   `fetch-depth: 0`, so the merge base resolves), so the block holds before
   and after.
2. Shrinks the captures and runs
   `publish_evidence.py <files> --ref "$GITHUB_REF_NAME" --commit "$GITHUB_SHA"`;
   the workflow token pushes the ref.
3. Writes the block with `evidence_block.py` into the open PR's description and
   the job summary (`--block-only`). It posts no PR comment.

When opening the PR, put the empty marker block in the Evidence section and
leave the capture URLs to the workflow. When editing the body later, read the
current body first and keep the block unchanged. The run is done when the block
names the head commit. A run that finished before the PR existed left the block
empty: start the workflow again on the branch.

## Fill the Evidence section

The `pr` skill owns the body. Fill its Evidence section from this plan. The
marked block holds the images; write the captions and gaps around it.

```markdown
## Evidence

Settings, 1280×800, light, seeded demo account.

<!-- luke-mode-evidence:start -->
Captures show commit 8d41c2e0a1b2c3d4e5f60718293a4b5c6d7e8f90.

| Before | After |
| --- | --- |
| ![settings before](<url>) | ![settings after](<url>) |

![checkout](<gif-url>)

[checkout.mp4](<video-url>)
<!-- luke-mode-evidence:end -->

Not captured: Android layout (no emulator in this environment). Produced by: `./gradlew :app:verifyScreenshots`.
```

Caption each pair with its recipe in one line. A surface the PR introduces
gets an After image alone. Name each planned capture that did not happen as
`Not captured: <what> (<reason>). Produced by: <command>`, where the command
runs the [prepared recipe](#prepare-a-capture-this-runtime-cannot-take). A bare
`Not captured` line, with no command, is allowed only when the project has no
harness that can produce the capture; the reason says so.
[Local verify](../playbooks/local-verify.md) runs the command and replaces the
line with the published capture.

Done when every planned capture is published in the marked block or named as
a gap in the Evidence section, every changed existing surface shows as a pair,
and the block names the head commit the captures show.
