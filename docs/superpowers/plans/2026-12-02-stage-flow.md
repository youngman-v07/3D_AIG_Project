# 스테이지 흐름 구현 계획: 대기실, 선택, 해금, 문

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 타이틀 → 대기실에서 보스 선택 → 아레나 → 승리 후 문으로 타이틀, 다음 보스 해금.

**Architecture:** 스테이지 목록은 ScriptableObject, 해금은 `PlayerPrefs`. 거리·안내·`E`는 `Interactable` 하나가 맡고, 대기실 선택 창과 아레나 문이 그 이벤트를 구독한다. 공용 `GameManager`는 그대로 두고 UI 쪽만 바꾼다.

**Tech Stack:** Unity 6.3 LTS, URP, Input System, uGUI, Blender(`Tools/Blender`), Unity MCP.

**Spec:** `docs/superpowers/specs/2026-12-02-stage-gates-design.md`

## Global Constraints
- `GameManager`, `Health`, `IDamageable`, `Scripts/Player/`는 수정하지 않는다. 새 스크립트는 `Scripts/UI/`, 네임스페이스 `BossRaid.UI`.
- private 필드 `_camelCase` + `[SerializeField]`, 매직 넘버 금지, 코루틴, `Update`에서 `GetComponent`/`Find`/문자열 연결 금지, 이벤트는 `OnDisable`에서 해제, 주석은 "왜"만, `Debug.Log` 남기지 않기.
- 한 번에 파일 1~2개 + MCP 컴파일 확인. 씬·프리팹·에셋 생성과 변경, ProjectSettings 변경은 하기 전에 사용자에게 묻는다. 커밋·푸시는 요청할 때만.
- 값(초기): 상호작용 4m, 키 `E`, 어두워짐 0.8초, 철창 2.0초·아래로 11.1m, 문짝 1.5초·100도, 대기실 안쪽 20×16×6m.
- UI는 1920×1080 기준 Canvas, 폰트 `Art/Fonts`.
- 자동 테스트는 없다. 컴파일 에러 0, `execute_code` 확인, 사람의 플레이 확인으로 검증한다.

## Review Focus
- ESC로 선택 창을 닫는 같은 프레임에 일시정지가 열리면 안 된다(Task 2).
- 버튼 연타·페이드 중 `E`/ESC: 씬 이동은 한 번, `timeScale`·커서가 정상(Task 2, 5).
- 저장값이 없거나 스테이지 수보다 큰 경우: 첫 스테이지는 항상 열림, 목록 범위를 넘지 않음(Task 1).
- 패배 후 "대기실로": 해금 변화 없이 대기실에서 조작·커서 정상(Task 5, 6).
- 보스가 쓰러지는 중 일시정지 → 계속하기: 해금과 문 열기가 정상(Task 5).

---

### Task 1: 스테이지 목록과 해금

**Files:** Create `Scripts/UI/StageCatalog.cs`, `Scripts/UI/StageProgress.cs` → 컴파일 → `Scripts/UI/Editor/StageProgressMenu.cs`

**Interfaces (Produces):**
- `StageCatalog : ScriptableObject`: `int Count`, `string DisplayName(int index)`, `string SceneName(int index)`, `int IndexOf(string sceneName)`(없으면 -1)
- `static class StageProgress`: `bool IsUnlocked(int index)`(0은 항상 true), `void Unlock(int index)`(더 낮은 값으로 내리지 않고 저장), `void Reset()`, `void UnlockAll()`
- 에디터 메뉴 `BossRaid/해금 초기화`, `BossRaid/모두 해금`

- [ ] **Step 1:** 작성, 컴파일 에러 0.
- [ ] **Step 2:** `execute_code`: `Reset()` 후 `IsUnlocked(0)==true`, `IsUnlocked(1)==false`; `Unlock(1)` 후 true; `Unlock(0)` 후에도 `IsUnlocked(1)==true`; `UnlockAll()` 후 `IsUnlocked(5)==true`. 끝나면 `Reset()`.

### Task 2: 상호작용, 선택 창, 일시정지

**Files:** Create `Scripts/UI/Interactable.cs`, `Scripts/UI/ScreenFade.cs` → `Scripts/UI/StageSelectPanel.cs` → `Scripts/UI/LobbyReturn.cs`, Modify `Scripts/UI/PauseMenu.cs`

**Interfaces (Produces):**
- `Interactable : MonoBehaviour`: 직렬화 `Transform _player`, `float _range = 4f`, `Key _key = Key.E`, `GameObject _prompt`, `Text _promptText`, `string _message`, `bool _available = true`. `void SetAvailable(bool)`, `event Action OnInteracted`. 수평 거리로 판정, `Time.timeScale > 0`일 때만. 안내는 상태가 바뀔 때만 켜고 꺼서 여러 개가 같은 UI를 써도 서로 끄지 않는다.
- `ScreenFade : MonoBehaviour`: 직렬화 `CanvasGroup _group`, `float _duration = 0.8f`. `bool IsBusy`, `void FadeOutThen(Action action)`(한 번만, `unscaledDeltaTime`).
- `StageSelectPanel : MonoBehaviour`(패널이 아닌 부모에 부착): 직렬화 `StageCatalog`, `Interactable _gate`, `PlayerInputLock`, `ScreenFade`, `GameObject _panel`, `Button[] _stageButtons`, `Text[] _stageLabels`, `string _lockedSuffix = " (잠김)"`, `Key _closeKey = Key.Escape`. `void Select(int index)`, `void Close()`, `bool BlocksPause`(열려 있거나 이번 프레임에 닫음).
- `LobbyReturn : MonoBehaviour`: 직렬화 `string _lobbySceneName = "Scene_Lobby"`, `_titleSceneName = "Scene_Title"`. `void GoToLobby()`, `void GoToTitle()`(둘 다 `timeScale = 1`).
- `PauseMenu`: 직렬화 `ResultScreen _resultScreen`, `StageSelectPanel _selectPanel` 추가. `_gameManager`는 없어도 된다.

- [ ] **Step 1:** `Interactable`, `ScreenFade` 작성, 컴파일 0.
- [ ] **Step 2:** `StageSelectPanel`: 열 때 해금 상태를 다시 읽고 잠긴 버튼은 `interactable = false`. 열려 있는 동안 `_gate.SetAvailable(false)`와 입력 잠금. 선택하면 페이드 후 `SceneManager.LoadScene`. 컴파일 0.
- [ ] **Step 3:** `LobbyReturn` 작성. `PauseMenu`의 ESC 무시 조건: `_selectPanel.BlocksPause`, 또는 `_resultScreen`이 있으면 `IsShowing`, 없으면 `_gameManager`가 있고 `IsGameOver`. `IsShowing`은 Task 5의 Step 1에서 만들므로 이 단계에서 `ResultScreen`에 `public bool IsShowing => _panel.activeSelf;`를 함께 추가한다. 컴파일 0.

### Task 3: 대기실 씬과 타이틀 연결

**Files:** Create `Scenes/Scene_Lobby.unity`, `Prefabs/StageCatalog.asset`; Modify `Scenes/Scene_Title.unity`, Build Settings

- [ ] **Step 1 (사용자 확인 후):** `StageCatalog` 에셋: ("바위 골렘", `Scene_BossTest`), ("흑기사와 하얀 늑대", `Scene_KnightTest`).
- [ ] **Step 2 (사용자 확인 후):** `Scene_BossTest` 복사본에서 플레이어, 카메라, 플레이어 HUD, `MenuCanvas`(눈 깜빡임 제외), `EventSystem`만 남긴다. 상자 방(바닥·벽 `Arena` 레이어, 안쪽 20×16×6m, +Z 벽 가운데 나무색 대문), 조명, 대문 앞 `Interactable`("E : 상대 고르기"), 선택 창, 페이드, `PlayerInputLock`, `LobbyReturn`을 둔다. 일시정지의 재시작 버튼은 숨기고 타이틀 버튼은 `LobbyReturn.GoToTitle`.
- [ ] **Step 3 (사용자 확인 후):** Build Settings에 `Scene_Lobby` 추가. `Scene_Title`의 `TitleMenu` 전투 씬 이름을 `Scene_Lobby`로.
- [ ] **Step 4:** 플레이 모드에서 대기실 로드, 콘솔 에러 0, 빈 참조 확인.
- [ ] **Step 5 (사람):** 타이틀 → 대기실 → `E` → 골렘 선택 → 눈 깜빡임 → 전투. 흑기사는 잠김. ESC로 창 닫기와 일시정지, 카메라가 벽·천장을 뚫지 않는지.

### Task 4: 아레나 문 분리

**Files:** Modify `Tools/Blender/colosseo_detail.py`, `Tools/Blender/build_colosseo.py`; 교체 `Art/Models/Arena_Colosseo.fbx`

**Interfaces (Produces):** 메쉬 8개 `Gate_N_DoorL`, `Gate_N_DoorR`, `Gate_N_Portcullis`, `Gate_N_Back`, `Gate_S_*`. `N`은 Unity +Z(`GATE_THETAS[0]`). 문짝 원점은 바닥의 바깥쪽 경첩. `L`/`R`은 아레나 안에서 문을 마주 본 기준.

- [ ] **Step 1:** `gate_niche`의 `wood_door`, `portcullis`, 문 뒤 `Void` 면을 별도 bmesh에 만들고 문짝은 가운데에서 둘로 나눈다. 난수 호출 순서를 유지해 다른 폐허 배치가 바뀌지 않게 한다. 새 오브젝트도 `turn_around`와 FBX 선택에 넣는다.
- [ ] **Step 2:** 닫힘·열림(철창 아래로 11.1m, 문짝 안쪽 100도) 렌더를 `.superpowers/gates/`에 만든다. Expected: 콜라이더 삼각형 수 동일, 렌더 삼각형 차이 1% 이내.
- [ ] **Step 3 (사용자 확인 후):** FBX 교체. `execute_code`로 `Arena_Colosseo.prefab`에 8개가 보이고 `M_Arena*` 머티리얼이 연결됐으며 `Gate_N_*`의 z > 0인지 확인. 안 보이면 알리고 프리팹에 추가한다.

### Task 5: 문 열기, 나가기, 해금, 결과 화면

**Files:** Create `Scripts/UI/StageGates.cs`, `Scripts/UI/GateExit.cs` → `Scripts/UI/StageClear.cs`, Modify `Scripts/UI/ResultScreen.cs`

**Interfaces:**
- Consumes: `Interactable`, `ScreenFade`, `StageCatalog`, `StageProgress`.
- `StageGates`: 직렬화 `GameManager`, `Gate[]`(중첩 직렬화 클래스: `Transform _doorLeft, _doorRight, _portcullis; Renderer _back`), `Material _openBackMaterial`, `_portcullisDrop = 11.1f`, `_portcullisTime = 2f`, `_doorAngle = 100f`, `_doorTime = 1.5f`. `event Action OnOpened`.
- `GateExit`(문마다): 직렬화 `StageGates`, `Interactable`, `ScreenFade`, `GameManager`. 시작 때 `SetAvailable(false)`, `OnOpened`에서 true, 상호작용 시 페이드 후 `GameManager.GoToTitle()`.
- `StageClear`: 직렬화 `GameManager`, `StageCatalog`. `OnGameEnded(true)`에서 `StageProgress.Unlock(index + 1)`; 현재 씬이 목록에 없거나 마지막이면 아무것도 안 함.
- `ResultScreen`: `[SerializeField] bool _showOnWin = true;` 꺼져 있으면 승리 때 잠금도 패널도 없음.

- [ ] **Step 1:** `StageGates`(승리 때만, 철창 → 문짝, 월드 up 축 회전, `back` 머티리얼 교체), `GateExit` 작성, 컴파일 0.
- [ ] **Step 2:** `StageClear`, `ResultScreen` 설정 추가, 컴파일 0.

### Task 6: 두 보스 씬 연결

**Files:** Modify `Scenes/Scene_BossTest.unity`, `Scenes/Scene_KnightTest.unity`; Create `Art/Materials/M_GateGlow.mat`

- [ ] **Step 1 (사용자 확인 후):** 씬마다 `StageGates`, 두 문 앞 `Interactable`("E : 나가기") + `GateExit`, `StageClear`, 안내·페이드 UI, 결과 패널에 "대기실로" 버튼(`LobbyReturn.GoToLobby`). `_showOnWin` 끔, `PauseMenu._resultScreen` 연결.
- [ ] **Step 2:** `execute_code`: 빈 참조 0, 문 앞 `Interactable`이 벽 안쪽에 있는지. 플레이 모드에서 보스를 `TakeDamage`로 처치 → 해금 저장, 7.5초 뒤 문 열림, 결과 패널 꺼짐, 콘솔 에러 0. 끝나면 해금을 `Reset()`.
- [ ] **Step 3 (사람):** 해금 초기화 → 타이틀 → 대기실 → 골렘 → `Shift+2` → 문 → `E` → 타이틀 → 대기실에서 흑기사 열림. 패배 → "대기실로". 문 연출이 어색하지 않은지.

### Task 7: 기록

**Files:** Modify `PROGRESS.md`

- [ ] **Step 1:** 새 흐름, 해금 메뉴, 통합 씬으로 옮길 부품, A에게 알릴 것(`E` 키, 대기실의 플레이어 복사본)을 적는다.
