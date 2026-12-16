# Media Essentials Library product scope

Media Essentials Library (MEL) is a keyboard-first terminal toolbox for focused
media-library analysis and administration. Its current focus is recurring
personal workflows. See the [README](../README.md) for installation and use,
the [architecture guide](architecture.md) for implementation boundaries and
[AGENTS.md](../AGENTS.md) for development authority and safety.

## What the tools report today

These descriptions explain current results. They do not settle open questions
about matching or how to report incomplete data.

- **Missing Episode Finder** compares a configured Plex TV library with expected
  episodes from TVMaze. It identifies episodes by season and episode number and
  marks future and unknown airdates as unaired. A show without a TVMaze match
  can disappear from the results just like a complete show. An empty report
  alone cannot establish that all shows were identified.
- **Duplicate Finder** compares two distinct Plex servers, using matching library
  types (movies or TV shows). Owned and shared servers are those available through
  the user's Plex account. The tool prefers shared provider IDs. Without a shared
  match it can fall back to an exact normalised title, known year and media type,
  even when identifiers disagree. It reports matches without modifying either library.

## Resource boundaries

Library content, media files, existing metadata and playlists created by users
or other applications remain read-only. New external writes require explicit
owner approval and the narrowest access needed for the approved purpose.

Recommendations and playlist creation are possible future functionality.
The anticipated write exception concerns only playlists MEL can establish
it created. No ownership mechanism or permission to create, update or delete
playlists has been approved. Approval to implement a write would still require
separate authorisation to exercise it against a live system.

## Supported environments

- **Windows** is the only officially supported application platform and the
  standalone executable distribution target. Application testing currently
  extends only to Windows. Preserve portable source execution elsewhere where
  practical. Other operating systems remain unverified and may be considered later.
- **Python 3.11** is the [minimum runtime](../pyproject.toml). Preserve that
  baseline even when developing with a newer interpreter. The declared range
  does not imply every version has been exercised by [CI](../.github/workflows/ci.yml).
- **Plex** is the only currently supported media server. TVMaze supplies episode
  metadata. Further providers require a concrete requirement and appropriate
  verification. There is no present requirement for a generic provider layer.

## Localisation

Maintain **English and German** together for new or changed application-generated
UI text, including validation, errors and empty results. English is the default
and fallback. Keep bundled keys and formatting placeholders compatible. Preserve
provider-supplied titles, library names and identifiers. Use English by default
for developer documentation and diagnostics.

Users can [customise translations](../README.md#customization) with partial
external files and overrides. Preserve discovery and fallback behaviour. Keep
existing keys when their meaning is unchanged and avoid breaking placeholder
contracts. Escalate incompatible changes. Bundled key parity does not require
complete external translations.

## Deliberately deferred decisions

- **Q1 — Audience and distribution.** The current personal use case and Windows
  releases leave the long-term audience and distribution strategy open.
- **Q2 — Provider scope.** Current Plex support does not establish permanent
  exclusivity. Other providers, such as Jellyfin, remain possibilities without
  a commitment to implement or support them.
