# Install and set up Edge Icon Controller

[한국어](GETTING-STARTED.ko.md) · [Full user guide](USER-GUIDE.en.md) · [Home](../README.md)

## Download the right file

Open the [0.1.0 preview release](https://github.com/wclee-k/Edge-Icon-Controller/releases/tag/v0.1.0).
Under **Assets**, download `Edge-Icon-Controller-Setup-0.1.0.exe` for installation.
`Source code (zip)` contains source files; it is not the installer.
The release also includes a portable ZIP, a Korean PDF manual and `SHA256SUMS.txt`.
An English manual is available in this repository as [USER-GUIDE.en.md](USER-GUIDE.en.md).

## Install and start

1. Run the setup EXE. Python is not required for this installer.
2. Open **Start → Edge Icon Controller**. A desktop shortcut is optional during setup and unchecked by default.
3. Fresh installations start with six default shortcuts, dial mode, click-to-open and auto-hide enabled.
4. Move the pointer to the right edge, then click the blue handle to open the dock.

## First settings

| What you want | Where to change it |
|---|---|
| Add an installed app | Start → Edge Icon Controller → **설치된 앱**; search and click its icon, then **저장** |
| Add a website or file | Gear → **바로가기 → 추가**, enter the name/address or browse, then **저장** |
| Reorder/edit/remove shortcuts | Start → Edge Icon Controller → **바로가기** |
| Open automatically at the edge | Gear → **모양 및 동작 → 열기 방식 → 마우스를 대면 자동으로 열기** → **저장** |
| Show on every screen | **다중 모니터 → 모든 모니터에 표시** → **저장** |
| Choose the curved dial | **표시 모드 → 다이얼 모드** → **저장** |

The current controls use Korean; the product name and Start-menu shortcut use **Edge Icon Controller**.
**저장** means Save and **취소** means Cancel.
Every setting changed on any monitor applies to all monitors connected to that computer.
GitHub transfers the program and source; it does not synchronize your personal settings between computers.

## Everyday use

Use the wheel to rotate the dial, click an icon to launch, and press Esc while the dock has focus to close.
After closing hover mode with Esc, move away from the edge and return before it reopens.
Drag desktop shortcuts, files or folders onto the dock to register them. The originals stay in place.
The top pin keeps the dock open; the gear opens the same full Settings page as the Start-menu icon.
The dial's pin and gear have matching compact boxes. There is no separate dock + button.

For notebook testing, continue with the [test checklist](NOTEBOOK-TEST.en.md).
For removal, quit using **Quit Edge Icon Controller**, then uninstall in Windows Settings → Apps.

GitHub download navigation: [official release guidance](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository).
