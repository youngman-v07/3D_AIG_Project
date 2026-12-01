# 타이틀·일시정지·옵션·조작법 UI 구현 계획

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 타이틀 화면, ESC 일시정지, 옵션(화면 모드·해상도·품질), 그림으로 된 조작법 창을 만들고 결과 화면에서 타이틀로 돌아갈 수 있게 한다.

**Architecture:** 씬마다 uGUI Canvas를 두고, 공통 창(옵션·조작법)과 버튼·키는 프리팹으로 공유한다. 일시정지와 결과 화면은 `PlayerInputLock`으로 A의 플레이어 컴포넌트 세 개를 잠시 끈다. 씬 이동은 `GameManager`의 공개 메서드로 모은다.

**Tech Stack:** Unity 6.3 (6000.3.22f1), URP, uGUI + TextMeshPro(`com.unity.ugui` 2.0.0, 네임스페이스 `TMPro`), Input System(`Keyboard.current`), MCP for Unity(콘솔 확인, 씬·프리팹 작업)

**Spec:** `docs/superpowers/specs/2026-11-30-title-pause-options-design.md`

## Global Constraints

- 새 스크립트는 `Assets/_Project/Scripts/UI`, 네임스페이스 `BossRaid.UI`. `GameManager`만 `BossRaid.Common`
- private 필드는 `_camelCase` + `[SerializeField]`, public 필드 금지, 매직 넘버는 인스펙터 값으로
- 지연 처리는 코루틴만 쓴다 (`async`/`await` 금지)
- 이벤트를 구독하면 `OnDisable`에서 해제한다
- 주석은 "왜"만. `Debug.Log`는 커밋 전에 지운다
- 한 태스크에 파일 1~2개만 수정한다. A의 파일(`Scripts/Player/*`)은 수정하지 않는다
- 씬 생성, 씬 오브젝트 배치, Build Settings 변경은 **할 때마다 사용자에게 먼저 묻는다**
- 커밋은 사용자가 요청할 때만 한다
- 플레이 판정은 사람이 한다. 각 태스크의 "플레이 확인"은 사용자에게 확인을 부탁하는 단계이고, AI가 "동작한다"고 단정하지 않는다
- 품질 이름: 0번 `Mobile` = "낮음", 1번 `PC` = "높음". ProjectSettings는 고치지 않는다
- 폰트: 제목 Black Han Sans, 본문 Noto Sans KR (Regular, Medium). `Assets/_Project/Art/Fonts`에 `OFL.txt`와 같이 둔다
- Canvas Scaler: Scale With Screen Size, 기준 1920×1080 (기존 Canvas와 같음)

### 테스트에 대해

프로젝트 스크립트에 asmdef가 없어 테스트 어셈블리가 `Assembly-CSharp`를 참조할 수 없다. 테스트를 위해 어셈블리 구조를 바꾸는 것은 범위 밖이다. 그래서 각 태스크의 확인은 (1) MCP `read_console`로 컴파일 에러 0개 확인, (2) 사용자에게 부탁하는 플레이 확인 체크리스트로 한다.

## Review Focus

1. **ESC로 계속하기를 누른 같은 프레임에 A의 카메라가 다시 켜지면, 카메라도 같은 ESC를 읽고 커서를 풀어 버린다.** → `PlayerInputLock.Unlock()`은 한 프레임 기다린 뒤 컴포넌트를 켜고 커서를 잠근다 (Task 2). 같은 이유로 "계속하기" 버튼 클릭이 공격으로 들어가는 것도 막힌다. 플레이 확인: ESC로 일시정지 → ESC로 계속 → 커서가 잠긴 채 시점이 돌아가야 한다.
2. **히트스톱 중 일시정지하면 `PlayerCombat.OnDisable`이 시간을 1로 되돌린다.** → 컴포넌트를 먼저 끄고 그다음 `timeScale = 0` (Task 3). 플레이 확인: 보스를 때린 직후 ESC → 0.5초 기다려도 보스가 멈춰 있어야 한다.
3. **일시정지 중에 재시작이나 나가기를 누르면 다음 씬이 멈춘 채 시작할 수 있다.** → `Restart()`와 `GoToTitle()` 둘 다 씬을 부르기 전에 `timeScale = 1` (Task 1). 플레이 확인: 일시정지 → 재시작 → 보스가 움직여야 한다.
4. **결과 화면에서 버튼을 누르면 A의 카메라가 커서를 다시 잠근다.** → 결과 화면이 뜰 때 `PlayerInputLock.Lock()` (Task 4). 플레이 확인: 패배 후 "타이틀로" 버튼을 마우스로 누를 수 있어야 한다.
5. **게임이 끝난 뒤 ESC를 누르면 결과 화면 위에 일시정지 창이 겹친다.** → `PauseMenu`는 `IsGameOver`면 ESC를 무시한다 (Task 3). 플레이 확인: 결과 화면에서 ESC를 눌러도 아무 일도 없어야 한다.

---

### Task 1: GameManager에 씬 이동 메서드 공개

**Files:**
- Modify: `Assets/_Project/Scripts/Common/GameManager.cs`

**Interfaces:**
- Produces: `public void Restart()` (기존 비공개를 공개로, 동작 동일), `public void GoToTitle()`, `[SerializeField] private string _titleSceneName = "Scene_Title";`

- [ ] **Step 1: `Restart()`를 `public`으로 바꾸고 `GoToTitle()`을 추가한다**

`GoToTitle()`은 `Restart()`처럼 `Time.timeScale = 1f` 후 `SceneManager.LoadScene(_titleSceneName)`. 기존 이벤트·프로퍼티·R키 동작은 그대로 둔다.

- [ ] **Step 2: 컴파일 확인**

MCP `read_console` (types: error). Expected: 에러 0개

- [ ] **Step 3: 변경 요약을 사용자에게 보고** (공개 API가 하나 늘고 하나 공개됨. CLAUDE.md 규칙 6)

---

### Task 2: PlayerInputLock

**Files:**
- Create: `Assets/_Project/Scripts/UI/PlayerInputLock.cs`

**Interfaces:**
- Consumes: A의 `BossRaid.Player.PlayerController`, `PlayerCombat`, `ThirdPersonCamera` (컴포넌트로 끄고 켜기만 한다)
- Produces: `public void Lock()`, `public void Unlock()`, `public bool IsLocked { get; }`

- [ ] **Step 1: 스크립트 작성**

- 필드: `[SerializeField] private Behaviour[] _playerInputs;` (인스펙터에서 세 컴포넌트 연결. A가 입력 스크립트를 추가하면 배열에만 넣으면 된다)
- `Lock()`: 진행 중인 Unlock 코루틴을 멈추고, 배열의 컴포넌트를 모두 끄고, `Cursor.lockState = None`, `Cursor.visible = true`
- `Unlock()`: 코루틴으로 `yield return null` 한 프레임 기다린 뒤 컴포넌트를 켜고 `Cursor.lockState = Locked`, `Cursor.visible = false`. 한 프레임 기다리는 이유를 주석으로 남긴다 (Review Focus 1)
- `IsLocked`는 `Lock()` 후 true, `Unlock()`이 컴포넌트를 켠 뒤 false

- [ ] **Step 2: 컴파일 확인** — `read_console` 에러 0개

- [ ] **Step 3: `Scene_BossTest`에 배치 (사용자에게 먼저 묻기)**

Canvas(결과 화면이 붙은 오브젝트)에 `PlayerInputLock`을 붙이고 `_playerInputs`에 Player의 `PlayerController`, `PlayerCombat`, Main Camera의 `ThirdPersonCamera`를 연결한다. 씬 저장.

---

### Task 3: PauseMenu

**Files:**
- Create: `Assets/_Project/Scripts/UI/PauseMenu.cs`

**Interfaces:**
- Consumes: `PlayerInputLock.Lock()/Unlock()` (Task 2), `GameManager.IsGameOver`, `Restart()`, `GoToTitle()` (Task 1)
- Produces: `public void Resume()`, `public void Pause()` (버튼 OnClick에서 씀)

- [ ] **Step 1: 스크립트 작성**

- 필드: `_gameManager`, `_inputLock`, `_panel`(GameObject), `_optionsPanel`(GameObject), `[SerializeField] private Key _pauseKey = Key.Escape;`
- `Update()`: `_gameManager.IsGameOver`면 무시. `_pauseKey`를 누르면 옵션 창이 열려 있으면 옵션 창만 닫고, 아니면 일시정지 토글
- `Pause()`: `_inputLock.Lock()` → 그다음 `Time.timeScale = 0f` → 패널 켜기. 순서 이유를 주석으로 (Review Focus 2)
- `Resume()`: 패널·옵션 창 끄기 → `Time.timeScale = 1f` → `_inputLock.Unlock()`
- 재시작·나가기 버튼은 인스펙터 OnClick에서 `GameManager.Restart` / `GoToTitle`에 직접 연결한다 (래퍼 메서드를 만들지 않는다)
- `Awake()`에서 패널을 끈다. `ResultScreen`처럼 패널이 아닌 Canvas에 붙인다

- [ ] **Step 2: 컴파일 확인** — `read_console` 에러 0개

---

### Task 4: ResultScreen에서 입력 막기

**Files:**
- Modify: `Assets/_Project/Scripts/UI/ResultScreen.cs`

**Interfaces:**
- Consumes: `PlayerInputLock.Lock()` (Task 2)

- [ ] **Step 1: `[SerializeField] private PlayerInputLock _inputLock;` 추가, `Show()`에서 `_inputLock.Lock()` 호출**

"타이틀로" 버튼은 Task 10에서 인스펙터로 `GameManager.GoToTitle`에 연결한다.

- [ ] **Step 2: 컴파일 확인** — `read_console` 에러 0개

---

### Task 5: OptionsMenu

**Files:**
- Create: `Assets/_Project/Scripts/UI/OptionsMenu.cs`

**Interfaces:**
- Produces: 드롭다운 3개의 `onValueChanged`에 연결할 `public void SetScreenMode(int index)`, `public void SetResolution(int index)`, `public void SetQuality(int index)`

- [ ] **Step 1: 스크립트 작성**

- 필드: `TMP_Dropdown` 3개, `[SerializeField] private string[] _qualityLabels = { "낮음", "높음" };`, `[SerializeField] private string[] _screenModeLabels = { "전체 화면", "창 모드" };`
- 화면 모드: 0 = `FullScreenMode.FullScreenWindow`, 1 = `FullScreenMode.Windowed`
- 해상도: `Screen.resolutions`에서 같은 가로×세로는 하나만 남긴 목록. 표시 형식 `"1920 × 1080"`
- 품질: `QualitySettings.SetQualityLevel(index, true)`. 라벨 수와 `QualitySettings.names.Length` 중 작은 쪽까지만 채운다
- 저장: 고를 때마다 `PlayerPrefs`에 저장. 키 이름은 구현자가 정한다 (상수로)
- `Awake()`: 저장된 값을 불러와 적용하고 드롭다운에 표시. 저장된 값이 없으면 현재 상태를 표시(품질 기본값은 현재 = 높음). 드롭다운에 값을 넣을 때 `SetValueWithoutNotify`로 이벤트가 다시 저장하지 않게 한다
- 저장된 해상도가 현재 목록에 없으면 현재 해상도를 쓴다

- [ ] **Step 2: 컴파일 확인** — `read_console` 에러 0개

---

### Task 6: TitleMenu

**Files:**
- Create: `Assets/_Project/Scripts/UI/TitleMenu.cs`

**Interfaces:**
- Produces: `public void StartGame()`, `public void QuitGame()`

- [ ] **Step 1: 스크립트 작성**

- 필드: `[SerializeField] private string _battleSceneName = "Scene_BossTest";`
- `Start()`: `Cursor.lockState = None`, `Cursor.visible = true` (전투에서 잠긴 채 넘어올 수 있음), `Time.timeScale = 1f`
- `StartGame()`: `SceneManager.LoadScene(_battleSceneName)`
- `QuitGame()`: `Application.Quit()` (에디터에서는 아무 일 없음, 주석 불필요)
- 조작법·옵션 창 열고 닫기는 버튼 OnClick에서 `GameObject.SetActive`로 직접 한다 (스크립트 없음)

- [ ] **Step 2: 컴파일 확인** — `read_console` 에러 0개

---

### Task 7: 폰트 준비 (사용자 작업 + 안내)

**Files:**
- 사용자가 추가: `Assets/_Project/Art/Fonts/BlackHanSans-Regular.ttf`, `NotoSansKR-Regular.ttf`, `NotoSansKR-Medium.ttf`, `OFL.txt`
- Create: `Assets/_Project/Art/Fonts/BlackHanSans SDF.asset`, `NotoSansKR-Regular SDF.asset`, `NotoSansKR-Medium SDF.asset`

- [ ] **Step 1: 폰트 파일이 있는지 확인.** 없으면 사용자에게 요청하고 기다린다
- [ ] **Step 2: TMP Essential Resources가 없으면 사용자에게 가져오기를 안내** (Window > TextMeshPro > Import TMP Essential Resources). 메뉴 경로가 확실하지 않으면 MCP `execute_menu_item` 전에 메뉴 목록을 확인한다
- [ ] **Step 3: 폰트 에셋 생성** — Atlas Population Mode는 Dynamic. Noto Sans KR Regular를 본문 기본, 나머지 둘은 필요한 곳에 지정. MCP로 만들 수 없으면 절차만 안내한다
- [ ] **Step 4: 확인** — 임시 텍스트 없이, 에셋 3개가 프로젝트 창에 있는지 `manage_asset`로 확인

---

### Task 8: 공통 프리팹 (버튼, 키, 마우스)

**Files:**
- Create: `Assets/_Project/Prefabs/UI/UI_Button.prefab`, `UI_Key.prefab`
- Create: `Assets/_Project/Art/UI/Mouse_Body.png`, `Mouse_Left.png`, `Mouse_Right.png`

- [ ] **Step 1: 마우스 스프라이트 3장 만들기** — 미리보기의 마우스 모양(몸통 + 왼쪽·오른쪽 버튼 반쪽). 흰색으로 만들어 Image 색으로 칠한다. 만드는 방법(에디터 코드로 PNG 저장 등)은 구현자가 정한다. Texture Type = Sprite
- [ ] **Step 2: `UI_Button`** — 배경 `#2A2720`, 테두리 `#5A5446`, 글자 `#E9E2D0`(Noto Sans KR Medium, 28pt 기준). Highlighted 색은 청록 `#5DCAA5` 계열
- [ ] **Step 3: `UI_Key`** — 배경 Image + TMP 글자. 기본 `#2A2720`/글자 `#888780`. 강조 색은 프리팹 인스턴스에서 바꾼다: 이동 `#993C1D`, 행동 `#0F6E56`, 차지 `#854F0B`
- [ ] **Step 4: 확인** — 프리팹 두 개를 열어 에러 없이 보이는지 `read_console` 에러 0개

---

### Task 9: 창 프리팹 (조작법, 옵션, 일시정지)

**Files:**
- Create: `Assets/_Project/Prefabs/UI/UI_GuidePanel.prefab`, `UI_OptionsPanel.prefab`, `UI_PauseMenu.prefab`

**Interfaces:**
- Consumes: `UI_Button`, `UI_Key`, 마우스 스프라이트 (Task 8), `OptionsMenu` (Task 5)

- [ ] **Step 1: `UI_GuidePanel`** — 설계 문서 "조작법 창"대로. 왼쪽 키 설명 7줄, 오른쪽 키보드 그림(`UI_Key` 조립) + 마우스, 아래 게임 방법 네 줄과 닫기 버튼. 닫기 OnClick = 자기 자신 `SetActive(false)`
- [ ] **Step 2: `UI_OptionsPanel`** — 드롭다운 3개(TMP_Dropdown)와 "바꾸면 바로 적용되고 저장됩니다" 안내, 닫기. `OptionsMenu`를 루트에 붙이고 드롭다운 연결
- [ ] **Step 3: `UI_PauseMenu`** — 반투명 배경 + 패널: 제목 "일시정지", 버튼 계속하기·재시작·옵션·나가기
- [ ] **Step 4: 확인** — `read_console` 에러 0개. 미리보기 화면과 비교하도록 스크린샷을 사용자에게 보여 준다 (MCP `manage_camera` screenshot)

---

### Task 10: Scene_BossTest 연결 (사용자에게 먼저 묻기)

**Files:**
- Modify: `Assets/_Project/Scenes/Scene_BossTest.unity`

- [ ] **Step 1: Canvas에 `UI_PauseMenu`, `UI_OptionsPanel` 배치, `PauseMenu` 컴포넌트를 Canvas에 붙이고 필드 연결.** 버튼 OnClick: 계속하기 → `PauseMenu.Resume`, 재시작 → `GameManager.Restart`, 옵션 → 옵션 패널 `SetActive(true)`, 나가기 → `GameManager.GoToTitle`
- [ ] **Step 2: 결과 패널에 `UI_Button`으로 "타이틀로" 추가 → `GameManager.GoToTitle`. `ResultScreen._inputLock` 연결**
- [ ] **Step 3: 확인** — `read_console` 에러 0개, 씬 저장
- [ ] **Step 4: 플레이 확인 (사용자)** — Review Focus 1~5 모두. 그리고 옵션에서 품질을 바꾸면 그림자 품질이 바뀌는지

---

### Task 11: Scene_Title 만들기 (사용자에게 먼저 묻기)

**Files:**
- Create: `Assets/_Project/Scenes/Scene_Title.unity`
- Modify: Build Settings (`ProjectSettings/EditorBuildSettings.asset`) — **ProjectSettings 수정이라 사용자 허락 필수**

- [ ] **Step 1: 씬 생성** — Main Camera(단색 배경 `#1A1813`), Directional Light, EventSystem(Input System UI 모듈), Canvas
- [ ] **Step 2: 타이틀 UI** — "STONE GOLEM"(청록, 작게), "BOSS RAID ARENA"(Black Han Sans), 버튼 4개: 게임 시작 → `TitleMenu.StartGame`, 조작법 → 조작법 패널 켜기, 옵션 → 옵션 패널 켜기, 종료 → `TitleMenu.QuitGame`. `UI_GuidePanel`, `UI_OptionsPanel` 배치(꺼진 상태)
- [ ] **Step 3: Build Settings** — `Scene_Title`을 0번에 추가 (허락 후)
- [ ] **Step 4: 확인** — `read_console` 에러 0개
- [ ] **Step 5: 플레이 확인 (사용자)** — 타이틀 → 시작 → 일시정지 → 나가기 → 타이틀(커서 보임) → 다시 시작. 조작법·옵션 창 열고 닫기

---

### Task 12: 기록 정리

**Files:**
- Modify: `PROGRESS.md`

- [ ] **Step 1: 완료 항목, 화면 모드·해상도는 빌드에서만 확인된다는 점, A에게 알릴 것 두 가지(입력 컴포넌트를 끄는 구조, 마우스 감도 공개 요청)를 적는다**
- [ ] **Step 2: `Debug.Log` 남은 것 검색** — Grep `Debug.Log` in `Assets/_Project/Scripts/UI`, `Common`. Expected: 0건
- [ ] **Step 3: 커밋은 사용자가 요청하면 한다**
