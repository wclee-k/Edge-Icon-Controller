# Local verification · 2026-12-08

## 0.1.1 final launch checks

- 92 automated tests passed, including already-foreground single-window reuse, preference for a new
  app window and cancellation of an earlier observer before a repeated reusable-app request.
- Native Gemini 1.24.1 reused its existing window on each of four monitors, both while visible and
  after being hidden: eight successful invocations. The first recorded visible Show events after
  routing were on the invoking monitor. Tests use physical cursor coordinates, matching a real dock click
  on mixed-DPI screens; logical cursor coordinates are not interchangeable across those screens.
- Five Calculator windows remained independent. Rapid browser launches stayed independent on the
  mixed-DPI HDMI and portrait monitors, with first Show events on their requested monitors.
- Websites and Calculator always request new windows. Native apps can reuse the activated window;
  only the selected application's window is routed. One reusable-app request supersedes the previous
  request so two observers cannot pull the same window between monitors.
- These are native event/geometry checks, not a high-speed camera measurement. Notebook hardware,
  physical cable reconnection and sleep/resume checks remain pending.

## Earlier 0.1.0 desktop baseline

This records the scope of the local checks, not a certification for every Windows PC.

Environment: Windows 11 build 26300, Python 3.12, PySide6 Essentials 6.12.1.

- 88 automated tests passed: settings recovery, entry validation, source-preserving drops,
  copy-only acceptance, bar overflow, dial cycling through twelve items, Esc/pin behavior,
  monitor identity and appearance profiles, original-app selection, favicon fetch/cache and modeless editor synchronization.
- Shared shortcuts: legacy primary-list migration preserves order, empty lists remain empty,
  and changes saved from a different monitor merge into an open editor while preserving unrelated draft edits.
- Four native docks received the same added item and ordering, and reloading settings retained that shared list.
- Saving opening method, mode, edge, opacity, dial opacity and relative position from a secondary
  monitor updated all four docks and survived reloading. Legacy profile overrides cannot reapply
  separate values, and an untouched open editor does not revert a remotely saved setting.
- Gear and Start-menu launch open the same full Settings page, starting with Shortcuts.
- Settings-only startup keeps hidden docks hidden, including pinned configurations. The dialog's
  screen and position are selected before showing; primary-only docks can open Settings on another
  invoking monitor. An eight-invocation native first-frame check covered four monitors and recorded
  zero unexpected dock Show events. One run measured 113 ms for the initial settings invocation and
  68 ms median to first paint; these timings exclude process startup and physical input.
- Saving an automatic website icon retries a failed lookup without duplicate requests. Preview URLs
  use the same normalization as saved URLs. Local HTTP tests cover failure/retry and caching; live
  Naver, Google and GitHub requests all supplied cached icons. Shared refresh preserves hide-fade progress.
  No dock + button remains. Dial pin/gear boxes match in compact size, with click-through
  outside the reduced controls. Fresh installations default to dial; saved bar choices persist.
  Direct installed-app selection rejects a duplicate selection. Draft-only inserted items retain
  their position across remote edits/additions/removals, for both Save and Cancel.
- Hover opening is optional; click remains the default. Hover tests cover dwell opening,
  cancellation when the pointer leaves or mode changes, Esc suppression until leaving the edge,
  and settings persistence.
- B glossy shortcut finish uses offset shadows, colored thickness, a double bevel and an upper-left reflection.
  Cached renders follow original alpha, including circles, folders and native cutouts; source icons and favicon
  files remain unchanged. Source-key changes refresh the finish automatically. Tests cover alpha preservation,
  source preservation and cache refresh. One 10,000-lookup cache run took 5.38 ms total.
- Icon refinement preserves native face colors and transparent cutouts without a white overlay.
  App identity distinguishes ChatGPT Classic's white circle from Codex's transparent black mark;
  Claude uses its original orange mark on transparency. The three visible icon extents differ by
  at most one logical pixel, using Classic's outer circle as the size reference. Tests also cover
  partially entered website URLs and source aspect ratios.
- Dial ring now has a translucent radial glass face, shaded bevel and lit inner/outer rims;
  all layers track the existing opacity slider. Hollow-center hit testing and dock bounds are unchanged.
- Mouse response after the B icon/ring update (native Qt, injected coordinates): median onset
  148 ms, worst 780 ms, median fully visible 300 ms.
  The earlier flat-icon control measured 167 / 318 ms median onset/fully-visible time; first native
  reveals can be slower (~0.7s in earlier B/flat runs). These are not physical-input measurements.
  All 16 brief edge passes cancelled; stationary-edge/Esc checks passed.
- Four connected monitors: all-monitor configuration reload created four distinct docks.
  Changing primary-only to all applied after saving. Each sampled hide frame retained its
  original geometry inside its own monitor.
- A temporary native test window was placed successfully on all four monitors, including
  mixed scaling and negative desktop coordinates. This does not prove every third-party app's window behavior.
- Launches now request additional windows and never select an existing window to move. Browser
  launches always use --new-window. Every placement observer binds one new HWND; queued browser
  requests proceed once the preceding HWND is identified. Previously existing hidden windows are
  excluded too. A bound observer settles for 350 ms after showing, with an eight-second maximum wait.
- Real Edge tests opened separate local test pages across primary/left monitors and, in a rapid
  two-request test, across the mixed-DPI HDMI/portrait monitors. Each first Show event was on its
  requested monitor. Existing browser rectangles and earlier new windows stayed unchanged.
  Controlled tests also verify independent YouTube and YouTube Music URL commands.
- Five real Calculator windows remained open simultaneously across all four monitors, including
  a repeated launch on the primary monitor. Earlier windows stayed in place. Transient UWP CoreWindow
  clients and DWM-cloaked surfaces are excluded when identifying visible frame windows.
- These checks cover the tested applications on this PC. Applications that enforce a single instance
  may decline additional windows; original shortcut arguments and elevation behavior remain intact.
- The installed-app catalog returned 256 entries on this computer; sample Shell apps supplied original icons.
- Naver's website icon was fetched directly and saved as a local PNG. Controlled local HTTP
  tests also exercised homepage icon discovery, cache reuse and private URL-path removal.
- Branded 0.1.0 setup compiled and upgraded the existing per-user installation successfully.
  The installed app and Start-menu entry use Edge Icon Controller; the original settings file
  remained byte-for-byte unchanged during setup and the legacy executable/Start-menu link were removed.
- A fresh frozen-app probe opened visible Edge Icon Controller Settings with dial mode,
  six default shortcuts and click opening. The installed executable and bundled nine-size icon
  matched the build/source. Runtime error log was empty after opening the installed Settings.
- The installed Shortcuts, Appearance and Information pages were checked in Windows; the
  selected dial and all-monitor settings and wclee-k credit were present.
- Public screenshots are captures of actual Qt widgets. The app-picker screenshot uses the
  standard Calculator and Paint entries for a shareable example.

Commands:

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests -v
.venv\Scripts\python.exe scripts\verify_windows.py
.venv\Scripts\python.exe scripts\verify_mouse.py
.venv\Scripts\python.exe scripts\render.py
```

Not independently covered: physical cable unplug/replug and port changes, every Explorer/browser
drag source, elevated/full-screen applications, every third-party app that reuses an existing window,
and installation on another computer. Windows 10 is within the intended support range but was not tested here.
The 0.1.0 preview is intended for notebook installation and further testing. Notebook validation remains pending.
