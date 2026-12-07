# Codex N 인계: Edge Icon Controller 노트북 검증

[English](CODEX-N-HANDOFF.en.md) · [체크리스트](NOTEBOOK-TEST.ko.md) · [데스크톱 결과](VERIFICATION.md)

## 목적

전달된 Edge Icon Controller 테스트 후보를 노트북에 설치하고 실제 노트북·외부 모니터에서 검증해 결과를 돌려줍니다.
노트북 검증은 아직 진행 전이며 데스크톱 통과만으로 노트북 정상 동작을 확정하지 않습니다.

프로그램 **Edge Icon Controller**, 제작자 **wclee-k**, 원본 코드 MIT, 버전 **0.1.1**입니다.
같은 버전명의 개발 후보가 있을 수 있으므로 릴리스의 SHA-256으로 정확한 파일을 구분합니다.

## 유지할 확정 동작

- 이름은 영문 **Edge Icon Controller**, 시작 메뉴·설정 창은 **Edge Icon Controller**.
- 시작 메뉴 등록이 기본이며 바탕화면 바로가기는 설치 중 선택합니다. 두 바로가기 모두 호출한 화면에서 전체 설정을 열고 숨겨진 독을 펼치지 않습니다.
- 독의 톱니바퀴는 시작 메뉴와 같은 전체 설정을 엽니다. 바로가기 탭도 포함합니다.
- 독의 + 버튼은 삭제했습니다. 전체 설정의 추가창·점 9개 앱 목록과 직접 설치된 앱 버튼은 유지합니다.
- 다이얼 압정·설정 박스는 같은 작은 크기이며, 줄어든 영역은 클릭을 통과시킵니다.
- 어느 화면에서 저장하든 바로가기·순서·열기 방식·바/다이얼·좌우·투명도·높이·숨김·고정 모두 전체 화면에 공통 적용합니다.
- 새 설치는 클릭 열기 기본, 자동 열기는 선택 사항입니다. Esc 후에는 가장자리에서 벗어나기 전 다시 열리지 않아야 합니다.
- 바는 6개까지 한 열, 7개부터 두 열. 다이얼은 안이 빈 투명 회색 반원 링이며 휠로 전체 항목을 순환합니다.
- 드롭은 바로가기 등록이며 원본을 이동·삭제하지 않습니다. 가능한 원래 프로그램·사이트 아이콘을 사용합니다.
- 숨길 때 옆 모니터로 창을 밀지 않습니다. 지원되는 실행 창은 누른 독의 모니터에 배치합니다.
- 노트북 검증 중 전역 단축키·매크로 추가나 정식 안정 릴리스 공개는 하지 않습니다.
- 사이트·계산기는 새 창, Gemini 같은 단일 창 앱은 기존 창을 호출 화면으로 이동합니다. 네이티브 바로가기를 자동으로 웹 주소로 바꾸지 않습니다.

## 시작 순서

1. [설치 안내](GETTING-STARTED.ko.md)를 읽고 전달된 셋업을 노트북에 설치합니다.
2. 노트북의 새 설정으로 시작합니다. 설정 공유는 PC 안의 화면 간 공유이며 데스크톱 개인 경로는 패키지에 포함하지 않습니다.
3. [N01–N15](NOTEBOOK-TEST.ko.md)를 실제 케이블 재연결·절전 복귀까지 확인합니다.
4. [결과 양식](NOTEBOOK-TEST-RESULTS.template.md)을 작성합니다. 없는 장비는 N/A입니다.

소스 검사는 `pyproject.toml`이 있는 저장소 폴더에서 진행합니다.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -e .
.venv\Scripts\python.exe -m unittest discover -s tests -v
.venv\Scripts\python.exe scripts\verify_windows.py
.venv\Scripts\python.exe scripts\verify_mouse.py
.venv\Scripts\python.exe -m edgedock --config .local\notebook-settings.json --settings
```

설치판에는 Python이 필요 없지만 소스 실행에는 필요합니다. 개발 시에는 별도 `--config`를 사용하세요.
현재 데스크톱 기준은 자동 검사 92개 통과, 4개 화면 네이티브 검사, 좌표 주입 방식의
자동 열기 시작 중앙값 약 170ms입니다. 노트북에서는 다시 측정합니다.

## 주요 파일

| 파일 | 역할 |
|---|---|
| `src/edgedock/model.py` | 유효성 검사·원자 저장·백업·공통 설정 표시 |
| `src/edgedock/controller.py` | 화면별 독 생성, 공통 저장, 이전 주 모니터 설정의 최초 통합 |
| `src/edgedock/ui.py` | 톱니/전체 설정 경로, 열린 편집창 병합, 드롭, 자동 열기, 제자리 숨김 |
| `src/edgedock/dial.py` | 휠 회전과 곡선 아이콘 배치 |
| `src/edgedock/installed.py`, `icons.py`, `favicons.py` | 설치 앱 목록, 원래 아이콘, 사이트 직접 캐시 |
| `src/edgedock/platform.py`, `placement.py`, `monitors.py` | Windows 실행·위치·모니터 식별 |
| `scripts/installer.iss` | 사용자별 설치·시작 메뉴 기본/바탕화면 선택 바로가기·업데이트 시 이전 한글 바로가기 정리 |

`shared_settings`가 없는 이전 설정은 처음 한 번 주 모니터의 실제 값으로 통합하고 개별 덮어쓰기를 제거합니다.
이후 재연결이나 주 화면 변경으로 예전 개별 값이 돌아오면 오류입니다.
열려 있던 설정창은 미수정 항목만 새 값으로 맞추고, 사용자가 편집한 미저장 내용은 저장/취소까지 유지합니다.

## 결과와 수정

환경·패키지 해시·항목별 결과·실패 재현 순서/빈도·필요한 로그를 전달합니다.
코드 수정 시 `codex/notebook-test` 브랜치를 사용하고 전후 동작, 관련 검사, 새 파일 해시를 기록하세요.
테스트 중 저장소 공개 범위 변경이나 안정 릴리스 게시는 하지 않습니다.

저장소/릴리스 주소와 함께 전달할 요청문:

> `docs/CODEX-N-HANDOFF.ko.md`와 `docs/NOTEBOOK-TEST.ko.md`를 읽고 이 Edge Icon Controller 후보를
> 노트북에 설치해 실제 모니터 환경에서 검증한 뒤 결과 양식을 작성해 주세요.
> 확정 동작을 유지하고 수정 사항과 파일 해시를 기록해 주세요. 노트북 설치·테스트를 진행해도 됩니다.
