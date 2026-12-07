# Edge Icon Controller

**Your favorite sites, apps and folders at the edge of your Windows desktop.**

**화면 가장자리에서 자주 쓰는 사이트·앱·폴더를 여는 Windows용 다이얼 런처입니다.**

Created by [wclee-k](https://github.com/wclee-k) · Independent Developer · MIT

[한국어](README.ko.md) · [English user guide](docs/USER-GUIDE.en.md) · [한글 사용설명서](docs/USER-GUIDE.ko.md)

[Download the Windows installer](https://github.com/wclee-k/Edge-Icon-Controller/releases/tag/v0.1.1) · [Installation and first settings](docs/GETTING-STARTED.en.md)

Version 0.1.1 is a **preview for notebook testing**. Desktop validation is complete; notebook and external-monitor reconnection tests are pending.

소스와 다운로드는 누구나 이용할 수 있습니다. 노트북 실기 검증은 진행 예정이며, 현재 프로그램 조작 항목은 한글입니다.

## Quick start / 빠른 사용 방법

| Step | English | 한국어 |
|---|---|---|
| 1 | Download and run the setup EXE from Releases. Python is not required. | Releases에서 셋업 EXE를 받아 실행하세요. Python 설치는 필요 없습니다. |
| 2 | Open **Start → Edge Icon Controller** to manage shortcuts and settings. | **시작 메뉴 → Edge Icon Controller**를 열어 바로가기와 설정을 관리하세요. |
| 3 | Move to the right edge and click the blue handle; click an icon to launch. | 오른쪽 화면 끝의 파란 손잡이를 클릭하고, 아이콘을 눌러 실행하세요. |
| 4 | Scroll the wheel to rotate the dial; press Esc to hide it. | 마우스 휠로 다이얼을 돌리고 Esc로 닫으세요. |
| 5 | Drag desktop shortcuts onto the dock, or use the gear → **바로가기 → 추가 / 설치된 앱**. | 바탕화면 아이콘을 끌어 넣거나 톱니바퀴 → **바로가기 → 추가 / 설치된 앱**을 사용하세요. |

[한국어 PDF 설명서 / Korean PDF manual](https://github.com/wclee-k/Edge-Icon-Controller/releases/download/v0.1.1/Edge-Icon-Controller-User-Guide.ko.pdf) · [English manual](docs/USER-GUIDE.en.md) · [한글 전체 설명](docs/USER-GUIDE.ko.md)

![Actual hollow dial, the default mode](docs/dial.png)
![Optional bar mode](docs/sidebar.png)

Move the pointer to the right edge to reveal a blue handle. Click the handle to open
the dock; press Esc to dismiss it. Auto-hide is enabled by default.
Appearance settings also offers automatic opening when the pointer dwells at the screen edge.
Click-to-open remains the default, and Esc waits for the pointer to leave before hover can reopen it.

## Features

- Bar mode: one column up to six items, two columns from seven onward, with overflow scrolling.
- Dial mode: a translucent gray half-ring with a hollow center; use the wheel to cycle through all items.
- Drag desktop shortcuts, websites, folders and documents into either mode or the settings list. Originals stay in place.
- Click the nine-dot **installed apps** button in the Add dialog, search, then click an app to add its shortcut.
- Original app/file and automatic website icons with preserved colors and transparency, plus raised edges and shadows. ChatGPT Classic uses a white circle; Codex and Claude keep transparent backgrounds with a comparable visible size. Website icons are fetched directly from the site and cached locally.
- Primary-monitor or all-monitor visibility; all settings are shared, including shortcuts, opening method, appearance and relative position.
- Stationary fade when hiding, so the dock does not slide onto an adjacent monitor.
- Pin, vertical dragging, tray menu, and optional login startup. No account, ads or telemetry.

## Install and use

Run `Edge-Icon-Controller-Setup-0.1.1.exe`. Open **Start → Edge Icon Controller**. The installer creates a Start-menu
shortcut by default; select the optional desktop shortcut during setup if desired. It installs per user and does not enable login startup automatically.
The portable ZIP is another option: extract the entire folder and keep `_internal` beside `EdgeIconController.exe`.

The Korean controls are documented with English equivalents in the [user guide](docs/USER-GUIDE.en.md).
The application interface currently uses Korean.
The Start-menu page retains shortcut management and a direct installed-app picker button.
The dock's gear opens the same full Settings page, including shortcut management, as the Start-menu icon.
The dock has one bottom settings button; add items through **바로가기 (Shortcuts) → 추가 (Add)** or **설치된 앱 (Installed apps)**.

Settings: `%LOCALAPPDATA%\EdgeDock\settings.json`; website icon cache: `%LOCALAPPDATA%\EdgeDock\icons`.
Settings are backed up before replacement. Keep these private files out of public repositories.

Windows-registered launchable apps populate the picker; software with no Windows app registration
or Start-menu shortcut can be added with the file browser instead. Website icons may be unavailable
offline or when a site blocks requests; the dock falls back to a letter tile.

Every monitor uses the same settings. Saving from any monitor updates all others, including
opening method, mode, edge, opacity, relative height, auto-hide and pinning as well as shortcuts.
Older separate settings are migrated once from the current primary monitor. Later primary-monitor
changes, reconnection and newly connected screens keep using the shared values.
Websites always request separate browser windows on the clicked dock's monitor, so YouTube and
YouTube Music do not share a window. Calculator also opens additional windows. Existing windows
are left in place. Each new window has its own placement observer; rapid requests for the same
browser wait only until the preceding window has an identity. When a native app such as Gemini
activates an existing window, that window follows the clicked dock's monitor. Apps that create
additional windows keep that behavior. Elevated or full-screen apps may control their own placement.

## Development

Windows 10/11; Python 3.11–3.14. Local checks use Python 3.12 and PySide6 Essentials.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -e . pyinstaller
.venv\Scripts\python.exe -m unittest discover -s tests -v
.venv\Scripts\python.exe -m edgedock --settings
.venv\Scripts\python.exe scripts\render.py
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\build.ps1
```

`scripts/verify_windows.py` runs native checks using temporary windows on connected monitors.
Compile `scripts/installer.iss` with Inno Setup after building the portable app.
Qt libraries remain replaceable in the folder distribution.

## Publication status and license

Source, tests, screenshots and English/Korean guides are published under MIT.
Installer, portable ZIP, Korean PDF manual and SHA-256 checksums are provided as
[release assets](https://github.com/wclee-k/Edge-Icon-Controller/releases/tag/v0.1.1).
Personal settings, icon caches and local development artifacts are excluded.
See the [desktop verification](docs/VERIFICATION.md) and [notebook test handoff](docs/CODEX-N-HANDOFF.en.md) for the tested scope and remaining checks.

Original code: [MIT](LICENSE). See [third-party notices](THIRD_PARTY_NOTICES.md) for Qt and included icons.
