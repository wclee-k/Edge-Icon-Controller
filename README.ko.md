# Edge Icon Controller

**자주 여는 사이트, 앱, 폴더를 화면 오른쪽 가장자리에.**

핸드폰 엣지 패널에서 영감을 받은 작은 Windows 데스크톱 런처입니다.
오른쪽 화면 끝에 마우스를 대면 파란 손잡이가 나타나고, 손잡이를 클릭하면 패널이 펼쳐집니다.

Created by [wclee-k](https://github.com/wclee-k) · Independent Developer · MIT

[English](README.md) · [한글 사용설명서](docs/USER-GUIDE.ko.md) · [User guide](docs/USER-GUIDE.en.md)

[Windows 설치 파일 다운로드](https://github.com/wclee-k/Edge-Icon-Controller/releases/tag/v0.1.1) · [설치와 첫 설정](docs/GETTING-STARTED.ko.md)

[한글 PDF 사용설명서](https://github.com/wclee-k/Edge-Icon-Controller/releases/download/v0.1.1/Edge-Icon-Controller-User-Guide.ko.pdf) · [English manual](docs/USER-GUIDE.en.md)

0.1.1은 **노트북 테스트용 미리보기 버전**입니다. 데스크톱 검증은 마쳤으며, 노트북과 외부 모니터 재연결 검증은 진행 예정입니다.

![기본 다이얼 모드](docs/dial.png)

| 선택형 바 모드 | 여러 항목 · 두 열 |
|:---:|:---:|
| ![실제 Qt 사이드바 화면](docs/sidebar.png) | ![실제 두 열 사이드바 화면](docs/sidebar-two-columns.png) |

위 이미지는 실제 프로그램 위젯을 렌더링한 화면입니다. 바탕화면 배경과 브라우저는
프로그램에 포함되지 않으며, 웹사이트는 사용자의 기본 브라우저에서 열립니다.

## 기능

- **오른쪽 엣지 패널**: 불투명 패널, 손잡이 클릭으로 열기, Esc로 닫기, 자동 숨김, 펼친 상태로 고정.
- **열기 방식 선택**: 기본은 손잡이 클릭. 설정에서 가장자리에 마우스를 대면 자동으로 펼치도록 바꿀 수 있습니다.
- **바탕화면에서 끌어 등록**: 프로그램/바로가기(`.exe`, `.lnk`), 웹사이트 바로가기(`.url`),
  폴더와 문서를 드래그하세요. 원본은 이동하거나 삭제하지 않습니다.
- **브라우저 링크 등록**: 주소창의 링크 아이콘 또는 웹 링크를 끌어 등록할 수 있습니다.
- **두 열 자동 배치**: 6개까지 한 열, 7개부터 두 열. 많은 항목은 패널 안에서 스크롤합니다.
- **다이얼 모드**: 속이 비어 있는 투명한 회색 반원 링. 휠을 돌려 모든 아이콘을 순환하고 클릭해 엽니다.
- **설치된 앱 선택**: 추가창 왼쪽 아래 점 9개 버튼 → 앱 이름 검색 → 아이콘 클릭으로 추가.
- **입체 아이콘**: 원래 색과 투명 배경을 유지하면서 테두리와 그림자로 깊이를 표현합니다. ChatGPT Classic은 흰 원 안에, Codex와 Claude는 배경 없이 비슷한 크기로 표시합니다.
- **원래 아이콘**: 프로그램·Windows 앱은 원래 아이콘을 사용합니다. 웹사이트는 자동 아이콘과 그린 등 색상을 지원합니다.
- **전체 설정 공유**: 어느 모니터에서 변경해도 바로가기·열기 방식·모드·높이·투명도·자동 숨김·고정이 모든 화면에 동일하게 적용됩니다.
- **모니터 안에서 숨김**: 위치를 화면 밖으로 밀지 않고 사라지므로 옆 모니터로 독이 넘어가지 않습니다.
- **하단 톱니바퀴**: 시작 메뉴와 같은 전체 설정을 엽니다. 바로가기·모양 및 동작·정보가 모두 표시됩니다.
- **높이 조절**: 손잡이 또는 열린 독의 빈 곳을 위아래로 끌어 이동.
- **알림 영역 메뉴**: 숨겨진 패널 펼치기, 설정, 종료.
- **로컬 설정**: 계정·광고·텔레메트리 없음. 자동 웹 아이콘은 등록한 사이트에서 직접 가져와 로컬에 보관합니다.
- **다중 실행 방지**: 다시 실행하면 기존 패널을 사용합니다. 시작 메뉴에서는 설정창부터 엽니다.

전역 단축키와 키보드 매크로는 현재 버전에 포함하지 않습니다.

## Windows에서 사용

Python이 없는 PC에서는 `Edge-Icon-Controller-Setup-0.1.1.exe`로 설치하세요.
**시작 메뉴 → Edge Icon Controller**으로 엽니다. 설치 중 선택하면 바탕화면 바로가기도 추가할 수 있습니다.
ZIP으로도 배포할 수 있습니다. ZIP을 풀고 `EdgeIconController/EdgeIconController.exe`를 실행하세요.
**폴더 안의 `_internal`도 함께 있어야 합니다.** 첫 실행 때 기본 바로가기 6개가 표시됩니다.
약 5초 후 자동으로 숨겨지면 화면 오른쪽 끝에 마우스를 대고 나타나는 파란 손잡이를 클릭하세요.

1. **추가**: 톱니바퀴 → **바로가기 → 추가 / 설치된 앱**, 또는 바탕화면 아이콘을 바/다이얼/설정 목록으로 끌어놓습니다.
2. **수정**: 아이콘을 우클릭하거나 시작 메뉴 → Edge Icon Controller → 바로가기를 엽니다.
3. **정렬**: 설정 목록을 드래그하거나 `위로` / `아래로`를 사용하고 **저장**합니다.
4. **고정**: 패널 맨 위의 핀을 누릅니다.
   고정 중에도 패널에 포커스가 있을 때 Esc를 누르면 닫힙니다.
5. **자동 실행**: 설정 → 모양 및 동작 → Windows 로그인 시 실행을 켭니다. 기본값은 꺼짐입니다.
6. **종료**: 손잡이/패널을 우클릭하거나 알림 영역 아이콘에서 **Quit Edge Icon Controller**를 선택합니다.

시작 메뉴의 관리 페이지에는 **설치된 앱** 버튼도 있습니다. 전체 앱 목록에서 바로 추가할 수 있습니다.
독 아래에는 톱니바퀴 하나만 표시됩니다. 추가창은 전체 설정의 **바로가기 → 추가**에서 엽니다.
다이얼의 상단 압정과 하단 설정 박스는 같은 작은 크기입니다.

Windows가 관리자 권한으로 실행 중인 앱에서 일반 권한 앱으로 드래그하는 것은 제한할 수 있습니다.
일반 바탕화면/탐색기에서 드래그하거나 설정 → 바로가기 → 추가의 찾아보기를 사용하세요.

### 설정 위치

`%LOCALAPPDATA%\EdgeDock\settings.json`

수정 전 설정은 `settings.bak.json`으로 보관합니다. 설정 파일이 손상되면 백업을 불러오고,
손상된 원본도 `settings.invalid-*.json`으로 남깁니다.
파일에는 등록한 주소와 로컬 경로가 있으므로 공개 저장소에는 올리지 마세요.

### 이 컴퓨터에 설치 / 제거

셋업은 현재 사용자의 `%LOCALAPPDATA%\Programs\Edge Icon Controller`에 설치하고
기본적으로 **시작 메뉴에 ‘Edge Icon Controller’ 바로가기**를 만들며, 설치 중 바탕화면 바로가기를 추가로 선택할 수 있습니다.
기존 버전에서 업데이트하면 기존 설치 경로와 사용자 설정을 유지합니다.
관리자 권한이 필요 없고 자동 실행을 임의로 켜지 않습니다.

제거할 때는 로그인 시 실행을 끄고 알림 영역에서 종료한 뒤 Windows **설정 → 앱 → 설치된 앱**에서 제거합니다.
`%LOCALAPPDATA%\EdgeDock`의 사용자 설정은 별도로 남습니다.
개발용 `scripts/install.ps1`은 간단한 폴더 복사 설치이며 셋업의 제거 등록은 포함하지 않습니다.

### 다중 모니터와 아이콘

모든 모니터로 저장한 뒤 각 화면의 오른쪽 끝으로 마우스를 이동하면 해당 화면의 손잡이가 나타납니다.
어느 독에서든 추가·수정·삭제·정렬한 바로가기는 모든 모니터에 함께 반영됩니다.
열기 방식·바/다이얼·좌우·투명도·높이·자동 숨김·고정 등 모든 설정도 공유합니다.
이전 버전의 개별 설정은 처음 한 번 주 모니터의 현재 설정으로 맞춥니다.
이후에는 주 모니터와 보조 모니터 구분 없이, 어디서 저장해도 전체에 적용됩니다.
새 모니터 연결, 재연결, 주 모니터 변경 후에도 같은 공통 설정을 사용합니다. 높이는 각 화면 작업 영역에 대한 비율로 적용됩니다.

사이트는 클릭한 독의 모니터에 별도 브라우저 창으로 엽니다. YouTube와 YouTube Music도 각각 새 창으로 열립니다.
계산기도 중복으로 열 수 있으며 기존 창은 그대로 둡니다. 새 창마다 위치를 따로 관리하고,
같은 브라우저를 빠르게 연속 호출할 때는 앞 창이 식별되는 즉시 다음 창을 실행합니다.
Gemini처럼 기존 창 하나를 다시 사용하는 앱은 그 창을 누른 독의 모니터로 옮깁니다.
새 창을 만드는 앱은 새 창으로 열며, 관리자 권한·전체 화면 앱은 배치를 자체 제어할 수 있습니다.

자동 아이콘은 사이트의 `favicon.ico` 또는 홈페이지의 아이콘 링크를 사용합니다.
제3자 아이콘 대행 서버와 브라우저 로그인 쿠키는 사용하지 않습니다.
가져올 수 없으면 첫 글자 아이콘으로 표시하고, 수동 아이콘/색상도 선택할 수 있습니다.
캐시는 `%LOCALAPPDATA%\EdgeDock\icons`에 저장합니다.

## 개발

Windows 10/11, Python 3.11~3.14 지원 범위입니다. 로컬 검증은 Windows + Python 3.12에서 합니다.
GUI는 PySide6 Essentials를 사용합니다. Windows 바깥에서 실행하는 것은 정식 지원 대상이 아닙니다.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -e .
.venv\Scripts\python.exe -m edgedock
```

분리된 설정으로 실행:

```powershell
.venv\Scripts\python.exe -m edgedock --config .local\test-settings.json
```

검사와 실행 파일 빌드:

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests -v
.venv\Scripts\python.exe -m pip install pyinstaller pillow
.venv\Scripts\python.exe scripts\render.py
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\build.ps1
# 실제 연결된 모니터에서 별도 테스트 창으로 점검
.venv\Scripts\python.exe scripts\verify_windows.py
# Inno Setup 설치 후 셋업 생성
ISCC.exe scripts\installer.iss
```

`dist/EdgeIconController`은 Qt DLL을 교체할 수 있는 폴더 형태로 배포합니다.
원본 코드를 바꾸어 테스트할 때와 배포 프로그램은 서로 다른 설정 파일을 사용하도록 권장합니다.

## 오픈소스와 배포

소스, 검사 코드, 실제 화면과 한·영 안내서를 MIT 라이선스로 공개합니다.
설치 EXE, 포터블 ZIP, 한글 PDF 설명서와 SHA-256 체크섬은
[Releases](https://github.com/wclee-k/Edge-Icon-Controller/releases/tag/v0.1.1)에서 받을 수 있습니다.
개인 설정, 아이콘 캐시, `.local`, `.tools`, `.venv`, `build`, `dist`, `tmp`, `output`은 소스에 포함하지 않습니다.
[데스크톱 검증 결과](docs/VERIFICATION.md)와 [노트북 인계 안내](docs/CODEX-N-HANDOFF.ko.md)에 완료한 검사와 남은 검사를 구분했습니다.

## 라이선스

원본 코드: [MIT](LICENSE). Qt와 브랜드 아이콘의 별도 조건은
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)를 참고하세요.
