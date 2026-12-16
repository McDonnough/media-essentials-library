# Media Essentials Library — Agent instructions

Operational summary of the owner-approved engineering contract v1.0.
Follow CONTRIBUTING.md and SECURITY.md. Only the owner may change this policy,
expand agent authority or grant a scoped exception.

## Ownership and delegation

- D0 Observe — investigate and report without changes.
- D1 Recommend — evaluate options and recommend a direction.
- D2 Plan — propose implementation and verification. Await approval before editing.
- D3 Execute — independently implement and verify an approved scope or approach.
- D4 Own — independently plan, implement and verify an approved outcome.

Default to D3 for implementation until the owner accepts verification readiness.
The owner may explicitly delegate isolated D4 tasks earlier. After acceptance,
default to D4 for well-specified tasks. Technical permissions and passing checks
do not confer engineering authority or human acceptance.

## Scope and architecture

- Confirm the outcome, scope, acceptance criteria, authority and safe verification
  path before implementation. Identify any gaps requiring owner acceptance.
- Read [product scope](docs/product.md) for supported environments, resource
  boundaries and localisation commitments. Follow the [architecture guide](docs/architecture.md)
  for component responsibilities, workflows and documented exceptions.
- Preserve the existing Python/Textual stack and behaviour. Obtain owner approval
  before introducing or materially extending direct screen-to-service access.
- Decide local implementation details independently. Change multiple components
  as needed and keep supporting refactoring proportionate. Report unrelated findings.
- Obtain approval for changes to product requirements, domain semantics, architecture,
  persistence compatibility, security boundaries, integrations or CI policy.
- Critique and recommend dependencies. The owner decides all runtime and development
  dependency changes, including versions, sources and tooling. Use approved tools.
  Avoid incidental installs or upgrades, especially with the unpinned PlexAPI fork.

## Credentials and external services

- Keep application development and verification offline by default. Public technical
  references and authorised development infrastructure are permitted. Live integration
  requires separate approval covering target, operations, data, scope and cleanup.
- Never independently access personal configuration, locales, logs, library data,
  real account responses or production credentials. Never disclose secrets or private
  server or media details. If exposed, stop the affected operation and report safely.
- Preserve read-only access to Plex, media files and metadata. Future writes require
  explicit approval and least privilege. The anticipated exception concerns only
  MEL-created playlists. Implementation approval never authorises live execution.

## Temporary verification restrictions

Until the owner accepts Phase 0.4 isolation, these restrictions apply even to the
general verification commands in README.md and CONTRIBUTING.md.

- Use static inspection, Ruff with `check --no-cache .` and direct bundled locale
  checks. Run targeted tests only after establishing isolation, including imports.
- Do not run unrestricted pytest or launch the application or executable unisolated.
  Even status-bar tests mount StartScreen, which loads configuration and keyring.
  A temporary config directory alone does not isolate credential reads or writes.
- Use synthetic data, isolated configuration and locales, fake credentials and
  offline substitutes or controlled local mock services. Control network access,
  browser opening, log destinations and global caches.

## Git ownership and collaboration

- Inspect status and base revision first. For authorised implementation, create or
  reuse your own task branch. Use a separate worktree when useful for isolation.
- Modify only branches and commits you created for this task. Obtain approval for
  others' branches or commits. Preserve unrelated work. Never modify local or remote
  `master`, merge into it, enable auto-merge or bypass protections.
- Incorporate other branches into your own by rebase (preferred) or merge. Leave the
  source unchanged and repeat relevant checks. Obtain explicit approval for rewriting
  published history, force pushes, destructive cleanup or stashing others' changes.
- Review staged changes and commit coherent task changes independently. Exclude
  generated artifacts and private data. Use imperative English semantic messages
  such as `docs: describe verification` or `fix(plex): reset the cached client`.
  Scope is optional. Types include feat, fix, refactor, test, docs, perf, build,
  ci, chore and style. Commit types do not decide release versions.
- After reviewing outgoing changes and destination, you may push your task branch
  to the designated repository, maintain its draft pull request and address relevant
  CI failures. Leave review readiness, backlog decisions and integration to the owner.
  Obtain approval for new issues, unrelated comments, assignments or review requests.
- You may recommend releases and prepare notes. The owner controls versions, release
  packages, tags and publication. Never activate release workflows independently.

## Escalation and completion

- Escalate material ambiguity, scope expansion, protected decisions or unsafe
  verification. Explain evidence, options, recommendation and consequences of delay.
  Pause affected work and continue safe independent tasks.
- Verify acceptance criteria, add relevant regression tests and maintain translations.
  Update affected documentation in the same task when documented behaviour, boundaries,
  compatibility or procedures change. Review the full diff. Never weaken checks to pass.
- Report outcome, changes, checks and results, Git/PR status, remaining risks and
  decisions. Identify skipped or blocked checks and why. Mark required verification
  incomplete unless the owner explicitly accepts the gap.
