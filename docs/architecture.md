# Media Essentials Library architecture

Use this guide to place new work in the existing Python/Textual application.
[Product scope](product.md) defines supported behaviour and resource boundaries.
[Agent instructions](../AGENTS.md) cover authority, verification and Git operations.

**Approved direction** guides new and changed code. **Current implementation**
describes what a contributor will encounter today. Existing exceptions are neither
precedents for new work nor authorisation to refactor them.

## Where new work belongs

**Approved direction**

| Component | Responsibility |
| --- | --- |
| Application | Own the Textual lifecycle, global bindings and shared application concerns. |
| Screens | Handle interaction, navigation, selections, worker lifecycle, progress and results. |
| Widgets | Provide reusable presentation and interaction. |
| Features | Coordinate multi-step workflows and implement domain calculations. |
| Models | Represent application data and approved domain concepts. |
| Services | Handle external protocols, client resources and conversion to application records. |

For a new analysis tool, let the screen collect selections and start a worker.
Have the feature coordinate retrieval, pass records into the calculation and
return results for the screen to present. This lets tests exercise domain rules
with synthetic records without starting Textual or contacting a provider.
Coordination and calculation can be functions in the same feature module.

~~~mermaid
flowchart LR
    Screen -->|worker for blocking work| Workflow[Feature workflow]
    Workflow --> Calculation[Domain calculation]
    Workflow --> Service
    Screen -. owner-approved simple operation .-> Service
    Service --> Provider[External system]
    Service --> Models[Application models]
    Calculation --> Models
~~~

A screen may invoke a service directly for a simple presentation need, such as
populating a selector, **with owner approval**. Obtain approval before adding or
materially extending this access. An approved design can cover the interaction.
Routine maintenance within the approved responsibility needs no repeat approval.
The background execution rules still apply.

## Startup and navigation

**Current implementation.** [main()](../src/media_essentials_library/__main__.py)
configures rotating file logging and starts the app.
[MediaEssentialsLibraryApp.on_mount()](../src/media_essentials_library/app.py)
loads the language, binds quit, pushes the start screen and starts an update
worker. It uses `asyncio.to_thread` to check GitHub Releases. Expected request
failures produce no update hint. The app keeps available update information for
the session and propagates it to [status bars](../src/media_essentials_library/widgets/status_bar.py).

[StartScreen](../src/media_essentials_library/screens/start.py) opens each tool
and Settings on Textual's screen stack. Settings returns the selected language
on dismissal so the start screen can update its labels.

## Execution and workflow examples

**Approved direction.** Keep network I/O and materially blocking work off
the UI execution path. Prefer existing Textual workers. Small, bounded local
operations can run synchronously. Keep UI changes in the Textual UI context.
Consider repeat execution, progress, failure recovery, dismissal, stale results
and cancellation. Worker exclusivity alone does not guarantee that a blocking
request has stopped.

**Current implementation and exceptions**

- **Missing Episode Finder.** [MissingEpisodesScreen](../src/media_essentials_library/screens/missing_episodes.py)
  starts a threaded scan worker and passes progress back with `call_from_thread`.
  [scan_library_for_missing_episodes()](../src/media_essentials_library/features/missing_episodes.py)
  coordinates Plex and TVMaze retrieval. An unhandled lookup error can end the scan.
  Library discovery still contacts Plex directly during `compose()`.
  The comparison function `find_missing_episodes()` itself fetches metadata, so a
  test of that calculation must also isolate the lookup.
- **Duplicate Finder.** [LibraryComparisonScreen](../src/media_essentials_library/screens/library_comparison.py)
  starts discovery on mount when a token is available. Its preload worker counts
  individual server failures and continues. Its comparison worker retrieves both
  inventories. This multi-step orchestration still lives in the screen.
  [find_library_duplicates()](../src/media_essentials_library/features/library_comparison.py)
  demonstrates the preferred calculation boundary by taking records as input
  and returning matches without I/O. Both tools handle worker completion and
  failures in the screen.

## Integration and state ownership

**Approved direction.** Prefer application records such as
[PlexMediaItem](../src/media_essentials_library/models/plex.py) for calculations
and presentation. Keep provider clients, credentials and protocol objects near
the relevant integration. Plex-specific records are appropriate. Introduce
abstractions only when concrete integration, lifecycle or testing needs justify them.

Keep transient selections and results with their screen or workflow. Services
should own provider-specific connections, throttling and caches. For long-lived
state, identify its owner, key, lifetime, freshness and invalidation rules,
treatment of empty or failed lookups, sensitivity and how tests isolate it.

**Current implementation and exceptions**

| Resource | Lifetime and behaviour |
| --- | --- |
| [Configured Plex client](../src/media_essentials_library/services/plex.py) | Missing Episode Finder uses the saved URL and token. The process caches `get_plex_server()` without a key derived from settings. Saving settings does not call `reset_plex_server()`, so the old connection can survive a change. |
| Discovered Plex clients | Duplicate Finder uses the account token for discovery and resource-specific credentials for connections. Raw PlexAPI resources cross the service boundary and the screen retains connected clients. |
| [TVMaze metadata](../src/media_essentials_library/services/metadata.py) | The service throttles requests and retries HTTP 429. It caches episode lists by show title for the process, including empty results for HTTP 404. There is no expiry. Throttle state is also shared across calls. |

## Configuration and credentials

**Approved direction.** Configuration coordinates preferences and
persistence. Keep secret operations in the credential service and avoid loading
credentials for preference-only consumers where practical. Keep authentication
material out of diagnostics and ordinary object representations.

**Current implementation.** [Configuration](../src/media_essentials_library/config.py)
stores URL, language and date format in JSON under the platform-specific app
directory. The runtime configuration also holds the token. Even language-only
reads can reach the [OS keyring](../src/media_essentials_library/services/secrets.py).
A failed keyring read is treated as empty. A legacy JSON token can then
be used. Saving writes or deletes the keyring entry before writing JSON. The
updates are not atomic. A temporary JSON directory still uses the real
keyring unless tests isolate credential access separately.

## Presentation and distribution

Keep calculations independent of display language. Translate stable domain
values in screens or widgets, as in `LibraryComparisonScreen._match_label()`.
[Localisation](../src/media_essentials_library/i18n.py) loads bundled resources
and merges user overrides. Preserve the [language commitments](product.md#localisation).

Source and [packaged startup](../packaging/pyinstaller_entry.py) use the same
entry point. Account for both [package data](../pyproject.toml) and the
[PyInstaller specification](../packaging/media-essentials-library.spec) when
changing resources or dynamic imports. The executable bundles locales, the logo,
keyring backends and version information. [Version lookup](../src/media_essentials_library/services/updates.py)
tries installed metadata before the bundled version. Avoid assuming a source checkout.

## Verification boundaries

The [guarded launcher](../tools/verify.py) and root pytest configuration share
[test-only protection](../tools/isolation.py). PlexAPI reads configuration at import,
so the synthetic dependency environment and transport guards precede collection.
Each test gets fresh MEL paths and fake credentials. The fixture clears the configured
Plex client, metadata cache and throttle timestamp on both sides of a successful test
boundary. Background work must finish before state can be reused. See the
[verification procedure](../CONTRIBUTING.md#isolated-verification).

## Maintaining decisions

Update this guide with approved boundary changes and remove exceptions when
resolved. Leave implementation details in source. For a consequential decision
whose rationale would otherwise be lost, record the owner's decision in
`docs/decisions/NNNN-descriptive-title.md`. Include status, date, context,
decision, alternatives and consequences. Link any superseding decision and retain
the original reasoning. Routine changes need no architectural decision record.
