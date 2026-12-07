# Handoff to Codex N: Edge Icon Controller notebook validation

[한국어](CODEX-N-HANDOFF.ko.md) · [Test checklist](NOTEBOOK-TEST.en.md) · [Desktop evidence](VERIFICATION.md)

## Objective

Install the supplied Edge Icon Controller test candidate on the notebook, verify it with the actual notebook/external-display
configuration, and report reproducible results. Notebook testing is pending; desktop checks are not proof of notebook behavior.

Product: **Edge Icon Controller**, original code MIT, creator **wclee-k**, version **0.1.1**.
Use the release's SHA-256 file to identify the exact build; multiple local candidates can share this version number.

## Requirements to preserve

- App, installer and shortcut branding is English: **Edge Icon Controller**, **Edge Icon Controller**.
- Setup creates the Start shortcut by default, with an optional desktop shortcut. Both open the full shortcut-management page on the invoking monitor without revealing hidden docks.
- The dock's gear opens the same full Settings page as the Start-menu icon, including Shortcuts.
- No dock + button remains. Use full Settings to add shortcuts or pick installed apps.
- Dial pin/gear boxes have matching compact dimensions; the reduced region is click-through.
- All saved values are common across every connected monitor, regardless of which screen made the change.
  This includes entries/order, opening method, bar/dial, edge, opacity, relative height, hide and pin.
- Fresh-install opening is **click**; **hover** is optional. Esc closes; hover cannot reopen until the pointer leaves the edge.
- Bar: up to six items in one column, from seven in two columns. Dial: hollow translucent gray half-ring, wheel cycles all items.
- File/link drops are registration by copy. Never move/delete the original. Use native/site icons when available.
- Hide in place; do not animate the window across a monitor boundary. Keep source-monitor launch routing for supported apps.
- Do not add global hotkeys/macros or publish a stable release as part of notebook validation.
- Websites/Calculator open additional windows; single-window native apps such as Gemini move their activated window to the invoking monitor. Never convert a native shortcut to a website automatically.

## Start here

1. Read [installation](GETTING-STARTED.en.md), then install the supplied setup on the notebook.
2. Start with fresh notebook settings. Shared settings are local to one PC; the desktop's personal paths are not part of the package.
3. Execute N01–N15 in the [notebook checklist](NOTEBOOK-TEST.en.md), including real cable reconnect and sleep/resume.
4. Fill [the result template](NOTEBOOK-TEST-RESULTS.template.md). Mark unavailable hardware N/A.

For source-level checks, open the source repository root (the folder containing `pyproject.toml`):

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -e .
.venv\Scripts\python.exe -m unittest discover -s tests -v
.venv\Scripts\python.exe scripts\verify_windows.py
.venv\Scripts\python.exe scripts\verify_mouse.py
.venv\Scripts\python.exe -m edgedock --config .local\notebook-settings.json --settings
```

The installed app does not require Python. The source workflow does. Use a separate `--config` file for development.
The current desktop baseline is 92 passing automated tests, four-monitor native checks, and a Qt-injected
mouse benchmark of about 170 ms median opening onset. Repeat measurements rather than assuming the same latency.

## Source map

| File | Responsibility |
|---|---|
| `src/edgedock/model.py` | Validation, atomic config/backup, shared-settings markers |
| `src/edgedock/controller.py` | One dock per selected monitor, global saves, one-time primary-settings migration |
| `src/edgedock/ui.py` | Gear/full settings routes, modeless editor rebasing, drag/drop, hover, stationary fade |
| `src/edgedock/dial.py` | Wheel-driven curved item placement |
| `src/edgedock/installed.py`, `icons.py`, `favicons.py` | App catalog, original icons and bounded direct-site favicon caching |
| `src/edgedock/platform.py`, `placement.py`, `monitors.py` | Windows launch/placement and monitor identity |
| `scripts/installer.iss` | Per-user setup, Start shortcut and optional desktop shortcut; removes the old Korean-named shortcut on update |

Older configs without `shared_settings` migrate once from the primary screen's effective settings and clear overrides.
After migration, reconnecting a screen or changing the primary screen must not restore separate values.
Open editors rebase untouched controls; retain deliberate unsaved changes until Save/Cancel.

## Return and fixes

Report environment, asset hashes, Pass/Fail/N/A, failures with steps/frequency, and sanitized relevant logs.
If fixing code, use a `codex/notebook-test` branch, explain the before/after behavior, run related tests,
and record the new build/hash. Do not change repository visibility or publish a stable release during testing.

Suggested prompt to send with the repository/release URL:

> Read `docs/CODEX-N-HANDOFF.en.md` and `docs/NOTEBOOK-TEST.en.md`. Install this exact Edge Icon Controller candidate
> on the notebook, test it with the actual displays, and return the completed result template.
> Preserve the approved behavior and document any fix and package hash. Notebook installation/testing is authorized.
