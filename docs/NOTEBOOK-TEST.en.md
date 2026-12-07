# Edge Icon Controller notebook test checklist

[한국어](NOTEBOOK-TEST.ko.md) · [Codex N handoff](CODEX-N-HANDOFF.en.md) · [Result template](NOTEBOOK-TEST-RESULTS.template.md)

Status: notebook validation is pending. Desktop results are in [VERIFICATION.md](VERIFICATION.md).
Use the same release assets and record their SHA-256 hashes before comparing results.

## Test environment

Record Windows version, display resolutions/scaling, notebook-only or external-monitor topology,
default browser, application version and package hash. Do not copy the desktop PC's private settings
as the notebook's initial configuration. A fresh notebook is expected to start with six items, dial mode and click opening.

## Checks

| ID | Procedure | Expected result |
|---|---|---|
| N01 | Install with the desktop option unchecked, then repeat with it checked; open Start → Edge Icon Controller | Start shortcut always exists; desktop shortcut follows the selected option; Settings opens; launch again uses one controller instance |
| N02 | Approach the right edge; click handle; press Esc | Click mode does not open on ordinary hover; click opens, Esc closes |
| N03 | Enable hover opening; enter/leave rapidly; hold at different edge heights; use Esc | Brief passes cancel; a held edge opens once, stays open, and Esc waits for leaving/re-entering |
| N04 | Add apps through the nine-dot picker and the full Settings button | Search and original icons work; clicking adds rather than launches; duplicate picker selection is not added twice |
| N05 | Drag `.lnk`, `.url`, an executable, folder, document and browser link onto bar/dial/settings | A shortcut is registered and the original remains; rejected drops do not move/delete source files |
| N06 | Add seven or more shortcuts in bar mode; switch to dial and rotate | Bar uses two columns; overflow scrolls; dial reaches every item without launching while scrolling |
| N07 | Click the hollow center of the translucent dial | Underlying desktop/window remains usable; only the intended ring and controls intercept clicks |
| N08 | Set all-monitor display; change opening/mode/opacity/edge/height/hide/pin from a secondary screen | Every screen receives the same saved settings immediately; reopening an untouched editor does not revert them |
| N09 | Launch YouTube, YouTube Music and Calculator repeatedly from different screens, including rapid clicks; also invoke Gemini while visible/hidden | Websites/Calculator create additional windows on the source monitor and leave earlier windows in place; the two websites do not move together; single-window Gemini moves its existing window to the invoking monitor without a later pull-back |
| N10 | Hide/unhide repeatedly along adjoining monitor edges | Dock never slides or leaves a visible trail on a neighboring screen |
| N11 | Test actual display scaling (including 125/150/200% if available), portrait and negative-position monitors | Dock stays within its screen; Settings controls and Save/Cancel remain reachable |
| N12 | Unplug/reconnect the external monitor, change primary display, dock/undock, sleep/resume | No crash or lost access; connected screens recover common settings; no old separate profile returns |
| N13 | Restart the app; optionally test login startup with the user's choice | Settings persist, startup setting is honored, and Start-menu launch still opens full Settings |
| N14 | Test online/offline website icons, including Naver | Available originals load/cache; unavailable icons fall back; a blocked icon request does not freeze the app |
| N15 | Uninstall after quitting | Start-menu app shortcut is removed; startup registration is cleaned; personal settings remain unless separately removed |

For N12, include unplugging while Settings is open as well as while the dock is pinned.
Repeat N03/N10 with bar and dial modes. Mark unavailable hardware cases **N/A**, never Pass.

## Report

Copy the [result template](NOTEBOOK-TEST-RESULTS.template.md), record Pass/Fail/N/A per ID,
and include expected/actual behavior, reproducible steps and frequency for failures.
Useful local artifacts are `runtime-errors.log`, `.local/windows-verification.json` and
`.local/mouse-response-verification.json`. Settings/logs can contain local paths; share only relevant excerpts.
Mouse benchmark timings use injected coordinates in Qt, so also record the notebook's physical-mouse experience.
