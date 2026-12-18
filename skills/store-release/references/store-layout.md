# Preferred store layout

The preferred place for store listings and upload-ready store files in a
repository. Use it in exactly two cases:

- **New layout.** The repository has no store documents yet. Create the
  listing files at the paths below.
- **Recommendation.** The user asks for a good, recommended, canonical,
  standard, or cleaner layout for store content. Recommend this layout.

In every other case the repository's own layout wins. Write to the store
documents where they already are. Do not move, rename, or restructure them, and
do not suggest a migration that the user did not ask for.

## Tree

```text
store/
├── README.md                      index: which file holds which store field
├── app-store/
│   ├── listing.md                 listing text, version notes, review notes
│   ├── screenshots/<device>/<locale>/
│   ├── creative/<locale>/         Header and Search Results images
│   └── preview/<locale>/          app preview videos and poster frames
├── play-store/
│   ├── listing.md                 listing text, version notes, reviewer notes
│   ├── screenshots/<locale>/
│   ├── graphics/<locale>/feature-graphic.png
│   ├── graphics/icon-512.png
│   └── preview/<locale>/          preview video (upload to YouTube)
└── production/                    sources and pipelines that render the uploads
```

Rules:

- Group by store first. Everything one console needs sits in one folder.
- `listing.md` holds every locale for that store, then a "Global fields"
  section. Field shape: the "New document shape" section of
  [app-store.md](app-store.md) and [play-store.md](play-store.md).
- `<locale>` folders use the store locale codes, such as `en-US` and `vi`.
- Keep upload-ready files apart from their sources. Files in `app-store/` and
  `play-store/` are final; `production/` holds what renders them, such as
  screenshot or video projects.
- Create a folder only when there is a file to put in it. This skill writes the
  text files only: `README.md` and each enabled store's `listing.md`.

## README.md

`store/README.md` is the index that the next agent or person reads first.
Write one table row for each file or folder that exists, and name the check
command when the project has one:

```markdown
# Store content

| Store field | App Store | Google Play |
| --- | --- | --- |
| Listing text and version notes | [app-store/listing.md](app-store/listing.md) | [play-store/listing.md](play-store/listing.md) |

Locales: en-US.

The `store-release` skill updates the listing files for each release.
```

Drop a column for a store that is not enabled. Add rows for screenshots,
graphics, or previews only when those folders exist.

## Recommending a migration

When the user asks for a good or canonical layout:

1. Compare the current layout to the tree above. If it already matches, say so.
2. Show a table that maps each current store file or folder to its new path.
3. List every reference to the old paths that must change: agent guidance
   files, READMEs, Makefile or package scripts, CI, and the other store
   skills' configuration or state.
4. Name tool-owned paths and keep them working. For example, fastlane
   `deliver` and `supply` read `fastlane/metadata/` by default: keep that
   folder, or update the fastlane configuration in the same change.
5. Move files only after the user approves the plan. Use `git mv` so history
   follows the files. Keep the move in its own change, apart from release
   copy edits.
