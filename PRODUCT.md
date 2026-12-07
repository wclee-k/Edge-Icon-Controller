# Edge Icon Controller

<!-- impeccable:product-schema 1 -->

## Platform

Windows desktop (native utility; not a web page or a mobile app).

## Stack

Python 3.12 + Qt for Python (PySide6 Essentials); self-contained Windows executable.
This implements the native approach proposed in the conversation and accepted with the build request.

## Users and purpose

The user wants phone-style edge panels on a desktop: click an icon to open a website,
installed application, or folder, without using a large launcher window.

## Confirmed requirements

- Product name: Edge Icon Controller in all app, installer, shortcut and documentation branding. MIT license, explicitly approved.
- Match the approved usage mockup: a dark rounded vertical panel, colorful familiar icons,
  small labels, pin button, one compact settings button, blue edge handle. No dock plus button.
  The default mode is a hollow translucent gray dial; bar mode is optional.
- Automatic hiding is ON by default. Near the right edge only the blue handle appears;
  click the handle to open a fully opaque panel. Esc dismisses the focused panel even if pinned.
  In the default click mode, ordinary hover does not open the panel; drag-hover still reveals it for adding entries.
  First version has no custom hotkeys or macros.
- Opening method is shared across monitors: click by default, or automatic opening after
  a short edge hover. Esc suppresses hover reopening until the pointer leaves the edge.
- One column for six or fewer entries. Seven or more entries use two columns; overflow scrolls.
- Add, edit, delete and reorder website, application and folder entries.
- Share all settings across monitors. Saving from primary or secondary has equal effect:
  shortcuts, ordering, opening method, mode, opacity, relative height, edge, auto-hide and pinning.
  Migrate older separate settings once from the current primary monitor; never reapply old
  per-monitor values after a reconnect or a primary-monitor change.
- Install and verify on this computer first. The user has authorized publication under
  wclee-k on GitHub with the MIT license, source, screenshots, bilingual guides and Windows release assets.
  Notebook testing is pending and will be performed separately using the setup file.
- Launch additional browser/Calculator windows on the invoking monitor and leave their earlier windows in place.
  Native apps that reuse one window, such as Gemini, move that activated window to the invoking monitor.
- Register in Start by default; offer an optional desktop shortcut during setup.

## Operating context

Windows desktop, Korean UI, default browser for sites, Windows launch for programs and folders.
The generated reference is a visual direction, not a screenshot of a built application.
The application's scope does not include the mock desktop wallpaper or the YouTube browser itself.

## Principles

- Keep the panel compact and visually close to the approved reference.
- Keep local settings recoverable and avoid accounts or telemetry. Fetch automatic website
  icons directly from the registered site, with a local cache.
- Open only the item the user selects; do not execute user-entered shell command strings.
- Preserve an exit and settings route through both the panel and the Windows notification area.
