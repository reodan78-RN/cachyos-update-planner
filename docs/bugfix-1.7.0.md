# Bugfix report 1.7.0 – planner does not start after a system update

**Date:** 2026-12-04 · **Affected:** all installs made with `install-desktop.sh` before 1.7.0 · **Fixed in:** 1.7.0

## Symptom

After the system update of 2026-12-04 (`linux-cachyos` 7.3.6-3 → 7.3.7-2 among others), neither
`update-planner` nor the menu entry starts. Neither does the tray icon, because it imports NiceGUI too. On the
command line:

```text
File "/usr/lib/python3.14/site-packages/pydantic/version.py", line 94, in _ensure_pydantic_core_version
SystemError: The installed pydantic-core version (2.50.2) is incompatible with the current pydantic version,
which requires 2.50.5.
```

## Root cause

The kernel was **not** the cause. It only arrived with the same update.

1. The installer creates the venv with `--system-site-packages` so that the system's `python-gobject` (GTK/WebKit
   window) and `pyside6` (tray) can be used.
2. `pip install` only installs a dependency into the venv if the system does not already satisfy it. NiceGUI →
   FastAPI → `pydantic` was therefore taken from `/usr/lib/python3.14/site-packages`, together with
   `pydantic-core`.
3. The update brought `python-pydantic` 2.14.2 → 2.14.4 from **`extra`**. `python-pydantic-core`, however, comes
   from **`cachyos-extra-v3`**, which was still at 2.50.2 (`extra` already has 2.50.5). pydantic 2.14.4 requires
   exactly pydantic-core 2.50.5 and stops at import.

So the planner depended on two system packages that CachyOS ships from different repositories, which can briefly
fall out of step after an update.

## Fix

- `packaging/install-desktop.sh`: `pip install --upgrade --ignore-installed "$SRC"`. Every pip dependency
  (NiceGUI, FastAPI, Starlette, pydantic, pydantic-core, httpx, pywebview …) is installed into the venv as a
  matching set from PyPI and comes before the system packages on `sys.path`. Only `python-gobject` and `pyside6`,
  which are not pip dependencies, still come from the system.
- The installer self-test also imports `pydantic`.
- `docs/installation.md`: new troubleshooting entry, and the appendix recommends `--ignore-installed`.
- Regression tests in `tests/test_packaging.py`.

## Verification

- Before the fix: `update-planner --browser -v` → `SystemError` (reproduced).
- New tests failed before the fix and pass after it. In total 259 tests passed, and `ruff check` reported no
  errors.
- Installer run: self-test passed, `update-planner --version` → `update-planner 1.7.0`.
- In the venv: `pydantic` 2.14.4 / `pydantic-core` 2.50.5 from `…/venv/lib/python3.14/site-packages`.
- `update-planner --browser`: web interface answers with HTTP 200 after 2 s, no errors in the log.
  `update-planner-tray --status` returns the update status as JSON.

## Action for existing installs

Rerun the installer once (no root needed):

```bash
packaging/install-desktop.sh
```

pip may then list conflicts for unrelated system packages (e.g. `awscli`, `torch`). It only sees them because of
`--system-site-packages`. They are not changed and can be ignored.

## Remaining risk

A Python minor upgrade (e.g. 3.14 → 3.15) still requires rerunning the installer, because the venv is tied to the
Python version. This was already the case before.
