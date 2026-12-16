# Contributing

Thanks for taking a look at Media Essentials Library. The project is small, so focused changes are
the easiest to review and merge.

## Development setup

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

## Isolated verification

Run the following checks from the repository root on Windows with the project environment.

```powershell
.\.venv\Scripts\python.exe -I tools\verify.py
.\.venv\Scripts\python.exe -m ruff check --no-cache .
```

Use the same launcher for collection and targeted runs.

```powershell
.\.venv\Scripts\python.exe -I tools\verify.py --collect-only
.\.venv\Scripts\python.exe -I tools\verify.py tests/test_runtime.py -x -v
.\.venv\Scripts\python.exe -I tools\verify.py tests/test_status_bar.py -q
```

The launcher requires Python isolated mode (`-I`), which ignores Python environment
overrides and the user site directory. It clears inherited `PYTEST_*` settings, disables
plugin autoload and the pytest cache, selects the project configuration and installs
guards before importing pytest. It accepts paths or node IDs under `tests/` and the
options shown above. Use a fresh process for each run.

CI runs `python -m pytest`. The root `conftest.py` installs the same protection before
test module collection, but Python startup, pytest arguments and plugins can run earlier
or bypass conftest discovery. An already imported MEL, PlexAPI, Textual or keyring
causes bootstrap to fail. Use the launcher locally. Direct pytest is only appropriate
in a controlled environment such as the existing CI job.

### Writing offline tests

- Use the normal MEL paths or `tmp_path`. Configuration, overrides and logs belong to
  the temporary session. Bundled translations remain real. Use synthetic credentials
  through MEL's credential service. Direct keyring operations are prohibited.
- Supply synthetic responses at the point of use. For example, replace
  `media_essentials_library.app.check_for_update` before mounting the app, even when
  a subclass defines its own mount handler. Capture expected links in the test app.
- Close applications, join threads and await workers before teardown. Unexpected
  operations fail verification even when caught. Fix the missing substitute or worker
  cleanup and rerun in a fresh process. Never disable the guards to obtain a pass.
- Keep real logging initialisation in a guarded child process. The bootstrap tests
  demonstrate this pattern. Arbitrary subprocesses do not inherit Python patches.
- For approved local TCP mocks only, bind a listener to `127.0.0.1` on port zero,
  listen and scope connections with `tools.isolation.local_service(listener)`.
  Close it after the context exits. The HTTP and provider guards remain active.

Windows asyncio needs a private runtime socket pair. A sandbox may deny its local
connection. Run the targeted runtime checks above and report the failure if the host
blocks it. Obtain appropriate execution permission before retrying in a compatible
environment. Keep arbitrary loopback access blocked.

These controls target accidental application access. They do not contain native code
or grant permission for live services. Recheck the PlexAPI import and logging assumptions
after dependency changes. The installed fork revision can vary across installations.

## Pull requests

- Keep changes focused on one bug, feature, or cleanup.
- Add or update tests for behavior changes.
- Update `README.md` when user-facing behavior changes.
- Avoid committing generated files from `build/`, `dist/`, caches, or virtual environments.
- Do not include tokens, server credentials, private URLs, or personal library data in commits,
  screenshots, logs, issues, or pull requests.

## Translations

Bundled translations live in `src/media_essentials_library/locales`. External translation files are
also supported for local customization; see `README.md` for the expected JSON structure.
