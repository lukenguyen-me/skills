# Reviewer notes

Load this file before writing or updating App Store "App Review notes" or
Play Console "App access" instructions, or when deciding whether a reviewer
needs a demo video.

A reviewer is a stranger with a fresh install, a test device, and a short
time box. They cannot ask questions before they decide. A feature they
cannot reach is a feature that does not work. Apple says over 40% of
unresolved submissions fail guideline 2.1 (App Completeness): demo accounts
that fail, features the reviewer cannot find, purchases they cannot see.
Good notes answer the reviewer's questions before they have them.

## Where the notes go

| Store | Field | Rules |
| --- | --- | --- |
| App Store | App Review Information > Notes | 4000 UTF-8 bytes. Plain text. Never shown to customers. Sign-in username and password have their own fields; Notes holds extra accounts, one-time codes, steps, and explanations. Documents and demo videos go in the Attachment field, with a one-line pointer in Notes. |
| Play Store | App content > App access | English. One set of instructions per account type. Play has no general notes field, so keep this text about reaching restricted functionality. |

Sign-in details must work for both stores:

- Work on the day of submission and through review. They must not expire.
- Reusable from any country. Geo-limited logins need an account that works
  everywhere.
- No live one-time code. Give a fixed code or an account that skips 2FA or
  OTP. Apple otherwise schedules a call, which adds days.
- One account per role (admin, member, child) when roles see different
  features.
- For third-party sign-in (Google, Facebook, SSO), the account for that
  service too.
- Already holding enough sample content to show every feature.
- App Store with auto-renewable subscriptions: an account whose
  subscription has expired, so the reviewer can walk the full purchase flow.

## Decide what this app needs

There is no fixed template. Each app needs different notes. Walk the app as
the reviewer will: fresh install, test account, no context. Then answer each
question below that applies to this app and skip the rest.

- **Access.** Does any feature need sign-in, an invite, a code, a QR code,
  a paid plan, or a specific region? How does the reviewer get in?
- **Reach.** Which features in this release, or in the app, does the
  reviewer not see on first launch? Features behind onboarding, behind
  existing data, behind time (a streak, a weekly report), behind location,
  behind hardware, or outside the app (widget, watch app, share extension,
  Shortcuts, notifications, background sync). Give the exact path to each.
- **Purchases.** Where is the paywall, which products does it offer, and how
  does the reviewer reach it? If a configured product does not appear in
  the app, say why.
- **Permissions.** For each sensitive permission (location, camera,
  contacts, health, tracking), when does the app ask, and what does the
  user get for it?
- **Dependencies.** Which outside services must be live for the app to work
  (your backend, a payment or data provider, an AI service)? Does the app
  behave differently by region?
- **Hardware.** Does a feature need a device the reviewer does not have?
  Plan a demo video (see "Demo video"), or offer a demo mode.
- **Easy to misread.** What could look like a bug or a guideline problem
  but is intended? For example, a sign-in wall with a reason behind it,
  user-generated content and where to report or block it, where account
  deletion lives, content from an external website, or an empty state that
  needs data to fill. Explain only what this app actually has.
- **Change.** For an update, what changed and where to find it? Apple
  rejects generic descriptions of new features. For a resubmission after a
  rejection, what was changed in response.
- **Context.** For a new app, or one in a regulated field, what does the app
  do, who is it for, and how does it make money? Which documents back the
  claims (licenses, medical clearance, rights to content)?

Completion: a reviewer following only these notes can sign in, reach every
feature and purchase this release adds, and has an answer for each thing in
the app that could be misread.

## Demo video

A demo video shows the reviewer a flow they cannot run themselves. This
skill does not record it. It decides whether one is needed, writes a shot
list for the owner, and leaves an `[[OWNER: demo video link]]` placeholder
in the notes.

Plan a video only when one of these applies:

- **Hardware.** The app pairs with or controls a device: Bluetooth, NFC,
  a wearable, a car, a medical or fitness device. Apple asks for a camera
  video, not a screen recording, that shows the app on a physical Apple
  device as it pairs and interacts with the hardware.
- **Out of reach.** The reviewer cannot reproduce the flow: it needs a
  place, a region, a time window, a physical setting (a venue QR code, a
  shop counter), an enterprise backend, or several people or devices at
  once.
- **Play permission declarations.** Play asks for a video link in the
  declaration form for background location and for each Android 14+
  foreground service type the app declares. The video shows the steps a
  user takes to trigger the feature. For location it also shows the
  in-app disclosure and the consent screen before the system dialog.
- **The reviewer asked.** After a rejection that asks for a video, record
  one. When review depends on that video, each resubmission needs one that
  matches the new build.

The shot list states, for each flow, what must be on screen and in what
order. Give the owner these rules with it:

- Record the build being submitted, on a real device, with demo data and
  Do Not Disturb on.
- Start at app launch. Record each flow in one continuous take. A cut
  inside the flow looks like something is hidden.
- Follow the same path, with the same UI labels, as the written notes.
- For hardware, keep the phone screen and the device in frame together,
  and show the device reacting.
- For permissions, show the in-app explanation, the system dialog, and the
  feature using the permission. A screen recording can miss system
  dialogs. Check the recording and film with a second camera if a dialog
  is missing.
- One short video per flow, usually under two minutes. Play wants one per
  declared foreground service type.
- No music, intro, speed-up, or marketing overlay. Short on-screen labels
  are fine when a step is hard to see.

Hosting:

- **App Store:** upload the file to the Attachment field, or link a file
  that opens without sign-in. Check that it is still attached to the new
  version before each submission.
- **Play:** an unlisted YouTube link, or a Google Drive link set to
  "Anyone with the link". Paste it into the declaration form.
- Open every link in a private browser window before submitting.

In the notes, add one line per video: what it shows and where it is. Add
timestamps when a video covers several steps.

## Shape

- Open with what the reviewer is looking at: one or two sentences on what
  the app does (new app) or what this version adds (update).
- Then access: accounts, codes, or "No sign-in needed."
- Then a short numbered path for each feature the reviewer must reach. Use
  the exact UI labels, in quotation marks, from the English UI strings.
- Then short explanations for purchases, permissions, and anything easy to
  misread.
- Plain text only. Line breaks and hyphens or numbers for lists. Short
  paragraphs.
- Use the shortest notes that cover every question that applied. Most apps
  need well under half the App Store limit.

Write the notes in English for both stores, even when the listing has other
locales. Write one App Store version and one Play version. They share facts
but Play keeps only the access part.

## Voice

The notes come from the developer to a colleague who has to test the app.
They should read like a message a careful developer typed by hand.

- Specific and checkable: `Tap "Restore" in "Settings" > "Backup".`, not
  `Users can easily restore their data.`
- Plain verbs, active voice, present tense. "We" for the team.
- Polite once. One "Thanks" at the end is enough.
- Calm and factual about limits: `The backup needs an iCloud account on
  the device.`

Before you finish, reread every sentence as the reviewer and rewrite any
that:

- sells instead of explains: "seamless", "powerful", "robust",
  "intuitive", "delightful", "cutting-edge", "elevate", "empower";
- fills space: "We are excited to share", "It is important to note",
  "Please do not hesitate to reach out", "We hope you enjoy";
- quotes the guidelines at the reviewer, or claims full compliance;
- groups things in threes for rhythm, or stacks em dashes, bold, or
  headings;
- states something the app does not do or the source does not show.

The reviewer is a person. Text that sounds like a template invites a closer
look. Text that sounds like the developer earns trust.

## Owner facts

Credentials, codes, phone numbers, documents, licenses, and hardware are
owner facts. Write `[[OWNER:...]]` placeholders for them, never invented
values. Before writing credentials into a store document, check how the
repository already handles them. When it does not store them, write a
placeholder that names the account role, such as
`[[OWNER: demo account with expired subscription]]`, so passwords stay out
of git. Use demo data only, never real customer data.

## Example

One app's notes, to show the voice. Another app needs different parts:
this one has no sign-in, so it spends its words on reach and purchases.

```text
This version adds "Backup", which saves a copy of the user's progress to their own iCloud Drive and restores it on another device.

No sign-in is needed. All features work without an account.

To test "Backup":
1. Open "Settings" > "Backup". The device must be signed in to iCloud.
2. Tap "Back Up Now".
3. Delete the app, install it again, and open "Settings" > "Backup" > "Restore".

"Backup" is part of the Plus subscription. On a fresh install, tapping "Backup" opens the paywall with the monthly and yearly plans.

"Add to Notebook" now suggests Hanzi for the pinyin you type. Open any lesson, tap "Add to Notebook", and type "ni hao".

Thanks for reviewing.
```
