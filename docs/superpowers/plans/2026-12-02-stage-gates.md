# 문 스테이지 전환 구현 계획
> **이 계획은 폐기됨(2026-12-02):** 흐름이 대기실·해금 방식으로 바뀌었다. 설계 문서 승인 후 새로 작성한다.

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 골렘을 잡으면 아레나의 두 문이 열리고, 앞문에서 `E`로 흑기사전, 뒷문에서 `E`로 타이틀에 간다.

**Architecture:** 아레나 FBX에서 문짝·철창·문 뒤 면을 별도 오브젝트로 분리한다. `StageGates`가 승리 이벤트로 문을 열고, 문마다 있는 `GateExit`가 거리·안내·`E`·씬 이동을 맡는다. 결과 화면과 일시정지는 UI 쪽 설정만 바꾼다.

**Tech Stack:** Blender(`Tools/Blender`), Unity 6.3 LTS, URP, Input System, uGUI, Unity MCP.

**Spec:** `docs/superpowers/specs/2026-12-02-stage-gates-design.md`

## Global Constraints
- `GameManager`, `Health`, `IDamageable`, `Scripts/Player/`는 수정하지 않는다. 새 스크립트는 `Scripts/UI/`, 네임스페이스 `BossRaid.UI`.
- private 필드 `_camelCase` + `[SerializeField]`, 매직 넘버 금지, 코루틴, `Update`에서 `GetComponent`/`Find`/문자열 연결 금지, 이벤트는 `OnDisable`에서 해제, 주석은 "왜"만.
- 한 번에 파일 1~2개 + MCP 컴파일 확인. 씬 오브젝트·프리팹 변경은 하기 전에 사용자에게 묻는다. 커밋·푸시는 요청할 때만.
- 수치(초기값): 열림 대기는 기존 7.5초, 철창 1.0초, 문짝 1.5초·100도, 상호작용 4m, 어두워짐 0.8초.
- 닫힌 아레나의 겉모습과 `Arena_Collider`는 지금과 같아야 한다.
- 자동 테스트는 없다. 검증은 컴파일 에러 0, `execute_code` 확인, 사람의 플레이 확인이다.

## Review Focus
- 문이 열리기 전에 `E`: 안내도 이동도 없어야 한다(Task 2).
- `E` 연타·어두워지는 중 `E`/ESC: 씬 이동은 한 번, 멈춘 채 남지 않아야 한다(Task 2, 3).
- 일시정지 중 `E`: 반응 없음(Task 2).
- 보스가 쓰러지는 동안 ESC → 계속하기: 문이 정상으로 열려야 한다(Task 3).
- 패배: 문은 닫힌 채 지금의 결과 화면과 R 재도전이 그대로여야 한다(Task 4).

---

### Task 1: 아레나 문 분리

**Files:** Modify `Tools/Blender/colosseo_detail.py`, `Tools/Blender/build_colosseo.py`; 교체 `Assets/_Project/Art/Models/Arena_Colosseo.fbx`

**Interfaces (Produces):** FBX 안의 메쉬 오브젝트 8개. `Gate_N_DoorL`, `Gate_N_DoorR`, `Gate_N_Portcullis`, `Gate_N_Back`과 같은 `Gate_S_*`. `N`은 Unity +Z(`GATE_THETAS[0]`), `S`는 -Z. 문짝의 원점은 바닥의 바깥쪽 경첩, 나머지는 문 바닥 중앙. `L`/`R`은 아레나 안에서 그 문을 마주 본 기준.

- [ ] **Step 1:** `gate_niche`에서 `wood_door`, `portcullis`, 문 뒤 `Void` 면을 아치 석재와 다른 bmesh에 만든다. `wood_door`는 가운데에서 두 장으로 나눈다(가로 철띠·징도 나눠 담고, 가운데 세로 철띠는 반씩). `Arena_Render`에 합치지 않고 각각 오브젝트로 만들어 원점을 옮긴 뒤 `turn_around`와 FBX 선택에 포함한다. 난수 호출 순서가 바뀌면 다른 폐허 배치가 달라지므로 호출 순서를 유지한다.
- [ ] **Step 2:** 블렌더로 실행해 닫힌 상태와 열린 상태(철창 +4.8m, 문짝 100도 안쪽)를 `gate` 시점으로 렌더한다. 출력은 `.superpowers/gates/`. Expected: `REPORT collider_tris`가 이전과 같고 삼각형 수 차이가 1% 이내.
- [ ] **Step 3 (사용자 확인 후):** 렌더를 보여 주고 승인받으면 FBX를 교체한다.
- [ ] **Step 4:** `execute_code`로 `Arena_Colosseo.prefab`에 8개 오브젝트가 보이는지, 머티리얼이 `M_Arena*`로 연결됐는지, `Gate_N_*`의 z > 0인지, 컴파일·임포트 에러 0인지 확인한다. 프리팹이 모델을 중첩하지 않아 새 오브젝트가 안 보이면 사용자에게 알리고 프리팹에 추가한다.

### Task 2: 문 열기와 나가기

**Files:** Create `Scripts/UI/StageGates.cs`, `Scripts/UI/GateExit.cs`

**Interfaces (Produces):**
- `StageGates : MonoBehaviour`: 직렬화 `GameManager _gameManager`, 중첩 `[Serializable] Gate { Transform doorLeft, doorRight, portcullis; Renderer back; }` 배열(필드는 private), `Material _openBackMaterial`, `float _portcullisRise = 4.8f`, `_portcullisTime = 1f`, `_doorAngle = 100f`, `_doorTime = 1.5f`. `bool IsOpen { get; }`(문짝까지 다 열린 뒤 true).
- `GateExit : MonoBehaviour`: `enum Destination { NextStage, Title }`, 직렬화 `StageGates _gates`, `GameManager _gameManager`, `Transform _player`, `float _range = 4f`, `Key _interactKey = Key.E`, `Destination _destination`, `string _nextSceneName`, `GameObject _prompt`, `Text _promptText`, `string _promptMessage`, `CanvasGroup _fade`, `float _fadeTime = 0.8f`. 위치는 자기 `transform`.

- [ ] **Step 1:** `StageGates`: `OnGameEnded(true)`에서만 코루틴 실행. 모든 문을 동시에 철창 → 문짝 순서로 연다. 문짝은 월드 up 축으로 돌려, 모델의 로컬 축과 상관없게 한다. 열기 시작할 때 `back`의 머티리얼을 교체한다. 컴파일 에러 0.
- [ ] **Step 2:** `GateExit`: 수평 거리로 판정. 조건(`IsOpen`, 범위 안, `Time.timeScale > 0`, 아직 안 나감)일 때만 안내를 켠다. 두 `GateExit`가 안내 UI를 함께 써도 서로 끄지 않도록, 상태가 바뀔 때만 켜고 끈다. `E` → `unscaledDeltaTime`으로 페이드 → `Title`이면 `GameManager.GoToTitle()`, 아니면 `Time.timeScale = 1` 후 `SceneManager.LoadScene(_nextSceneName)`. 컴파일 에러 0.

### Task 3: 결과 화면과 일시정지

**Files:** Modify `Scripts/UI/ResultScreen.cs`, `Scripts/UI/PauseMenu.cs`

**Interfaces (Produces):** `ResultScreen`: `[SerializeField] bool _showOnWin = true;` `public bool IsShowing`. `PauseMenu`: `[SerializeField] ResultScreen _resultScreen;`

- [ ] **Step 1:** `_showOnWin`이 꺼져 있으면 승리 때 입력 잠금도 패널도 하지 않는다. 패배는 그대로.
- [ ] **Step 2:** `PauseMenu`는 `_resultScreen`이 있으면 `IsShowing`일 때만 ESC를 무시하고, 없으면 지금처럼 `IsGameOver`로 판단한다(연결 안 한 씬의 동작 유지). 일시정지 중에 결과 화면이 뜨는 경우는 없는지 확인한다(`timeScale` 0이면 대기 코루틴도 멈춘다). 컴파일 에러 0.

### Task 4: 골렘 씬 연결

**Files:** Modify `Scenes/Scene_BossTest.unity`; 머티리얼 `Art/Materials/M_GateGlow.mat`

- [ ] **Step 1 (사용자 확인 후):** `StageGates` 오브젝트, 두 문 앞의 `GateExit`(앞문: `NextStage`, `Scene_KnightTest`, "E : 다음 상대에게" / 뒷문: `Title`, "E : 타이틀로"), 안내·페이드 Canvas(1920×1080 기준, `Art/Fonts` 폰트, 페이드는 `blocksRaycasts` 끔)를 추가한다. 발광 머티리얼 `M_GateGlow`를 만든다. `ResultScreen._showOnWin` 끔, `PauseMenu._resultScreen` 연결.
- [ ] **Step 2:** `execute_code`로 빈 참조 0, 문 위치와 `GateExit`의 수평 거리가 벽 안쪽(플레이어가 4m 안에 설 수 있는 위치)인지 확인한다.
- [ ] **Step 3:** 플레이 모드에서 보스를 처치(`TakeDamage`)해 7.5초 뒤 `IsOpen`이 되는지, 결과 패널이 꺼져 있는지, 콘솔 에러 0을 확인한다.
- [ ] **Step 4 (사람):** `Shift+2` → 문 열림 → 앞문 `E` → 흑기사전(HP 가득) / 뒷문 `E` → 타이틀. 닫힌 문에서 무반응, 쓰러지는 중 ESC, 패배 후 R, 문 연출이 어색하지 않은지.

### Task 5: 기록

**Files:** Modify `PROGRESS.md`

- [ ] **Step 1:** 스테이지 순서, 문 전환, `Shift+2` 확인 방법, 통합 씬으로 옮길 부품, A에게 알릴 것(`E` 키 사용)을 적는다.
