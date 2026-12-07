# Edge Icon Controller 설치와 첫 설정

[English](GETTING-STARTED.en.md) · [전체 사용설명서](USER-GUIDE.ko.md) · [처음으로](../README.ko.md)

## 설치 파일 받기

[0.1.1 미리보기 릴리스](https://github.com/wclee-k/Edge-Icon-Controller/releases/tag/v0.1.1)를 여세요.
**Assets**에서 `Edge-Icon-Controller-Setup-0.1.1.exe`를 받으면 됩니다.
`Source code (zip)`은 개발용 소스이며 설치 파일이 아닙니다.
포터블 ZIP, 한글 PDF 설명서와 `SHA256SUMS.txt`도 함께 제공합니다.
영문 설명서는 저장소의 [USER-GUIDE.en.md](USER-GUIDE.en.md)에서 볼 수 있습니다.

## 설치와 실행

1. 셋업 EXE를 실행합니다. 설치판은 Python을 따로 설치할 필요가 없습니다.
2. **시작 메뉴 → Edge Icon Controller**를 엽니다. 설치 중 바탕화면 바로가기를 추가로 선택할 수 있으며 기본값은 체크 해제입니다.
3. 새 PC의 기본값은 바로가기 6개, 다이얼 모드, 클릭 열기, 자동 숨김 켜짐입니다.
4. 화면 오른쪽 끝에 마우스를 대고 파란 손잡이를 클릭하면 독이 열립니다.

## 처음 설정하기

| 원하는 작업 | 설정 경로 |
|---|---|
| 설치된 프로그램 추가 | 시작 메뉴 → Edge Icon Controller → **설치된 앱** → 검색·아이콘 선택 → **저장** |
| 사이트·파일 추가 | 톱니바퀴 → **바로가기 → 추가** → 이름·주소 입력 또는 찾아보기 → **저장** |
| 순서·수정·삭제 | 시작 메뉴 → Edge Icon Controller → **바로가기** |
| 마우스를 대면 자동 열기 | 톱니바퀴 → **모양 및 동작 → 열기 방식 → 마우스를 대면 자동으로 열기** → **저장** |
| 모든 모니터에 표시 | **다중 모니터 → 모든 모니터에 표시** → **저장** |
| 반원 다이얼 사용 | **표시 모드 → 다이얼 모드** → **저장** |

프로그램명과 시작 메뉴 이름은 **Edge Icon Controller**으로 통일되어 있고, 현재 조작 항목은 한글입니다.
어느 모니터에서 설정을 바꾸든 해당 컴퓨터의 전체 화면에 동일하게 적용됩니다.
GitHub로 프로그램과 소스를 전달해도 PC 간 개인 설정이 자동으로 동기화되지는 않습니다.

## 기본 조작

다이얼은 휠로 회전하고 아이콘을 눌러 실행합니다. 독에 포커스가 있을 때 Esc로 닫습니다.
자동 열기를 Esc로 닫은 뒤에는 가장자리에서 마우스를 벗어났다가 다시 가져오세요.
바탕화면 아이콘·파일·폴더를 끌어 넣어도 원본은 그대로 남습니다.
상단 핀은 펼친 상태 고정이며, 톱니바퀴에서는 시작 메뉴와 같은 전체 설정을 엽니다.
독의 별도 + 버튼은 없으며, 다이얼의 압정·설정 박스는 같은 작은 크기입니다.

노트북 검증은 [테스트 체크리스트](NOTEBOOK-TEST.ko.md)를 이어서 사용하세요.
제거할 때는 **Quit Edge Icon Controller**으로 종료한 뒤 Windows 설정 → 앱에서 제거합니다.

깃허브 다운로드 위치 참고: [공식 릴리스 안내](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository).
