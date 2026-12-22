# Capture

How to get [real](../SKILL.md#real) evidence, by surface.

- **During setup**, build one **capture command** per surface with a screen, in the project's own stack, so every agent captures the same way instead of improvising sign-in and timing. Agents then use it on every PR.
- **For one PR in a project that was not set up**, take the same five steps yourself, reusing what the project already has (an e2e suite, a dev script). Scripts, tools and captures go in a temporary folder outside the repository.

## The capture command

Whatever the stack, the same five steps:

1. **Start** what the surface needs, from the commit you are capturing: the dev server, a local database with its migrations, an emulator. A server that already answers may be running other code, so use a free port. Wait on a real readiness signal (a health endpoint, the page returning 200), not a fixed sleep.
2. **Sign in** with development credentials from the project's local config (an example env file it copies when missing), never real accounts.
3. **Load test records** when asked (a `--seed` flag) into the development database, through the app or the project's seed, so screens show content instead of an empty state. The app then reads and renders them itself. For a change that is [only visual](../SKILL.md#real), intercepted requests or a mock mode can supply the data instead; label the capture as mocked. Real customer data stays out of evidence.
4. **Capture** each requested screen to a gitignored folder (or the temporary one), at 2x scale, named `<surface>-<before|after>[-<variant>].png` with letters, digits, `.`, `_` and `-` only. Variants are `dark`, `mobile`, or a state name.
5. **Stop** only what it started.

A capture command also exposes the started, signed-in session as a function (the project's equivalent of `withApp(opts, async ({ page, shot }) => ...)`) for states that need clicks or typing; the one-line command covers plain pages.

Run it from a clean start and open the image before relying on it.

## By surface

**Web UI.** Playwright, in the project's language: a dev dependency during setup, otherwise the project's own copy or one installed in the temporary folder. Sign in through the app's login endpoint with the browser context's request client, so the cookie lands in the context; fall back to filling the form. Viewports 1280x800 and 390x844 (`--mobile`), `colorScheme` for `--dark`, `waitUntil: networkidle` before the screenshot. In a Claude cloud session Chromium is preinstalled: pin `playwright` to the version already installed there (`node -e "console.log(require('playwright/package.json').version)"`), and fall back to `executablePath: '/opt/pw-browsers/chromium'` when the default launch fails. Elsewhere, `npx playwright install chromium` once. An existing e2e suite can take screenshots instead. One that intercepts requests (`page.route`, a mock server) serves visual changes only; for a functional change, turn that off or capture outside it.

**iOS or macOS app.** Needs a Mac with Xcode, so it runs on a local machine, not a cloud session. Boot a simulator, install the build, launch with a deep link or launch argument to the state, override the status bar, then screenshot:
```bash
xcrun simctl status_bar booted override --time 9:41 --batteryLevel 100 --cellularBars 4
xcrun simctl openurl booted 'myapp://settings'
xcrun simctl io booted screenshot settings-after.png
```
Dark: `xcrun simctl ui booted appearance dark`. Recording: `xcrun simctl io booted recordVideo flow.mp4`, then convert to GIF.

**Android app.** Start an emulator, install, launch to the state with an intent, then `adb exec-out screencap -p > settings-after.png`. Dark: `adb shell cmd uimode night yes`. Recording: `adb shell screenrecord`.

**Desktop app.** Electron: Playwright's `_electron.launch`, then the same page API as the web. Other toolkits: the toolkit's test driver, or an OS screenshot of the app window.

**HTTP API or backend.** No screenshot. Start the service locally with its development database and call it over HTTP with a development account; paste the command and the full response (status line included) in a code block. For a changed response, show it before and after.

**CLI or TUI.** The command and its real output in a code block. For a TUI whose layout is the change, a screenshot of the terminal or a short recording.

**Integration, webhook or background job.** Point the app at the provider's sandbox or a development instance, trigger the change from the app, then show both sides: the app's output, and the record, message or event on the receiving side, fetched from there.

**Library.** A short script that calls the changed code, and its output, beside the test run.

## Before and after

A change to something that already exists is shown as a pair from the same steps. The before state exists only until the first edit: capture it from the base first. When edits already exist, build the base in a temporary worktree (`git worktree add <tmp> <base-sha>`), run it on a free port, capture, and remove the worktree. In a project that was not set up, export the base into the temporary folder instead (`git archive <base-sha> | tar -x -C <tmp>`), which leaves the repository's own state alone.

## Bug fixes

Write the test that reproduces the bug first and run it on the unfixed code: it must fail for the reason in the report. Then fix and run it again. Paste both runs. A test that passes on the unfixed code does not reproduce the bug.

## Recordings

For flows, animation or gestures: Playwright's `recordVideo` context option, `simctl io recordVideo`, or `adb shell screenrecord`, then a GIF small enough to stay under 10 MB (`ffmpeg -i flow.webm -vf "fps=10,scale=720:-1" flow.gif`). A GIF shows inline in the PR; a video shows as a link.
