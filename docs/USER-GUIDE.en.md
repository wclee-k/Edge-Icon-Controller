# Edge Icon Controller user guide

[한국어](USER-GUIDE.ko.md) · [Project overview](../README.md)

The current application uses Korean labels. This guide provides their English meanings.

## Install and open

Run the setup EXE, then open **Edge Icon Controller** from Start.
A Start-menu app shortcut is created by default; a desktop shortcut is optional during setup.
Share the setup EXE when installing on another PC.
Login startup is optional: **모양 및 동작 (Appearance and behavior)** →
**Windows 로그인 시 Edge Icon Controller 실행 (Run Edge Icon Controller at Windows login)**.

## Open, hide and move

Move the pointer to the right edge of a screen to reveal the blue handle. Click to open.
Press Esc while the dock has focus to dismiss it, including when pinned.
Auto-hide closes the dock after the pointer leaves. The top pin keeps it open.
Drag the handle or a blank dock area vertically to change its height.
Hiding fades the window in place rather than sliding it onto a neighboring screen.

Under **모양 및 동작 (Appearance and behavior)** → **열기 방식 (Opening method)** choose
click-to-open or **마우스를 대면 자동으로 열기 (Open automatically on hover)**. Hover opens after
about 0.1–0.2 seconds at the edge. After Esc, move away from the edge and back to reopen.
Click remains the default; a change made on any monitor applies to every monitor.

## Add shortcuts

**Installed apps:** open the gear → **바로가기 (Shortcuts) → 설치된 앱 (Installed apps)**. Alternatively, choose **추가 (Add)**, then the bottom-left nine-dot **설치된 앱 (Installed apps)** button.
Search by name and click an app icon to add it. Apps added in Settings are applied with
**저장 (Save)** in the Settings window.

![Installed-app button](add-shortcut.png)
![App-picker example](installed-apps.png)

**Websites:** open the gear → **바로가기 (Shortcuts) → 추가 (Add)**, enter a name and address, select **자동 · 사이트 아이콘 (Automatic site icon)**,
then Save. Website icons are fetched directly from that site's favicon or homepage icon link,
without third-party icon services or browser login cookies. A letter tile is the fallback.
Colors include **그린 (Green)**. Programs and Windows apps use their original icons when available.

**Drag and drop:** drop desktop/Explorer `.lnk`, `.exe`, `.url`, folders, documents or browser links
onto the bar, dial or settings list. Original files remain in place.

Changes made directly from the dock are saved immediately and remain if an already-open
settings editor is cancelled. Changes made only inside the settings list remain a draft until Save.

## Edit and reorder

Right-click a dock icon to edit or remove it, or open Start → **Edge Icon Controller** → **바로가기 (Shortcuts)**.
The Start-menu management page is retained, with an **설치된 앱 (Installed apps)** button for the full app catalog.
The dock's gear opens the same full Settings page as the Start-menu icon, including Shortcuts,
Appearance and behavior, and Information. The dock has no separate + button. In dial mode,
the pin and settings controls have matching compact boxes; the removed area is click-through.
Drag items within the settings list or use **위로 / 아래로 (Up / Down)**, then Save.
Removing a dock item does not uninstall the program or delete the original file. Up to 100 shortcuts are supported.

## Display modes

Open the gear → **모양 및 동작 (Appearance and behavior)** → **표시 모드 (Display mode)**.

| Mode | Behavior |
|---|---|
| 바 모드 (Bar) | One column for up to six items, two columns from seven; wheel scrolls overflow |
| 다이얼 모드 (Dial) | Translucent hollow half-ring; wheel cycles through all items, click launches |

Dial background opacity defaults to 22%. Lower values make the background more transparent.
Icons and labels retain their own clarity.

## Multiple monitors

Under **다중 모니터 (Multiple monitors)** choose **주 모니터에만 표시 (Primary only)** or
**모든 모니터에 표시 (All monitors)**, then Save. Auto-hidden handles appear only when the
pointer approaches each screen's configured edge. Shortcuts and their order are shared: adding,
editing, removing or reordering from any monitor applies to all monitors. Older separate lists
are migrated once from the current primary monitor. Opening method, mode, edge, transparency,
relative height, auto-hide and pinning are also shared. Save from any screen's gear to update all screens.

Reconnection, new screens and primary-monitor changes continue using the shared settings.
Vertical position uses a proportion of each monitor's working area.
Websites request separate browser windows on the source dock's monitor. YouTube and YouTube Music
open independently, and Calculator can open additional windows too. Existing windows remain in place.
If a native app such as Gemini activates its existing window, the dock moves that window to the invoking monitor.
Applications that open additional windows retain that behavior. Elevated or full-screen apps may control their own placement.

## Troubleshooting and removal

- Missing handle: check the edge of that monitor and the display scope in Start-menu Settings.
- Drop rejected: use a normal-permission desktop/Explorer window or the Add dialog's file browser.
- Missing site icon: check connectivity or choose a manual icon/color; blocked/unavailable icons use a letter tile.
- Quit: notification-area menu → **Quit Edge Icon Controller**.
- Uninstall: disable login startup, quit, then remove Edge Icon Controller in Windows **Settings → Apps → Installed apps**.

Settings, backups and icon caches remain under `%LOCALAPPDATA%\EdgeDock`. Do not publish these private files.

Created by [wclee-k](https://github.com/wclee-k) · MIT
