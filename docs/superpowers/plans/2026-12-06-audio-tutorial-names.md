# 소리·이펙트, 튜토리얼, 보스 이름 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 보스 4종에 칭호·이름을 넣고, 이벤트 구독형 소리·이펙트 기반을 만들고, 별도 튜토리얼 씬을 추가한다.

**Architecture:** `AudioManager`(풀 `AudioSource`)와 `SoundLibrary`(ScriptableObject)가 `SoundId`로 클립을 찾는다. 각 시스템이 가진 기존 이벤트를 구독하는 얇은 연결 컴포넌트가 `Play`를 부른다. 튜토리얼은 `Scene_Tutorial` 하나와 코루틴 기반 `TutorialDirector`로 단계를 진행한다. 이름은 데이터/인스펙터 필드로만 바꾼다.

**Tech Stack:** Unity 6.3 LTS (6000.3.x), URP, Input System(신규), C# 코루틴, Python 3(WAV 합성, 표준 라이브러리 `wave`/`struct`/`math`/`random`만 사용).

**Spec:** `docs/superpowers/specs/2026-12-06-audio-tutorial-names-design.md`

## Global Constraints

- `CLAUDE.md` 규약: 네임스페이스 `BossRaid.Common` / `BossRaid.Player` / `BossRaid.Boss` / `BossRaid.UI`; private 필드 `_camelCase` + `[SerializeField]`; public 필드 금지; 매직 넘버 금지(인스펙터 노출); 비동기·지연은 코루틴만(`async`/`await` 금지); `Update`에서 `GetComponent`/`Find`/문자열 연결 금지; 이벤트 구독은 `OnDisable`/`OnDestroy`에서 해제; 주석은 "왜"만; `Debug.Log`는 커밋 전에 삭제.
- 레거시 `Input.GetKey` 계열 금지, 새 Input System만 사용.
- 한 번에 파일 1~2개만 수정한다. 담당 폴더(`Scripts/Boss`, `Scripts/UI`, `Scripts/Common`) 밖인 `Scripts/Player` 수정은 사용자에게 먼저 묻는다.
- 씬 오브젝트 생성·삭제, 프리팹 연결, `Scene_Tutorial` 생성은 사용자 허락 후에만 한다. 허락이 없으면 절차만 안내한다.
- 공개 API와 이벤트 시그니처는 바꾸지 않는다(추가만 허용). `Scene_Arena`는 편집하지 않는다.
- `Assets/` 밖 파일(ProjectSettings, Packages/manifest.json)은 수정하지 않는다. 새 스크립트는 `Assets/_Project/Scripts/{Common,UI,Boss,Player}` 중 한 곳에 둔다.
- 코드 작성 후 반드시 MCP `read_console`로 컴파일 에러를 확인한다. 플레이 테스트 판정은 사람이 한다("잘 동작합니다"라고 단정하지 않는다).
- 이름 문자열(정확히 이 값, 오타 정정 반영): 골렘 "무너지지 않는 거신" → 2페이즈 "묶인 돌의 수문장 <바르니트>"; 흑기사 "붉은 달의 서약기사 <이든>"; 늑대 "달의 사냥개" → 2페이즈 "달을 잃은 늑대 <페른>"; 황제 "콜로세움의 주인" → 2·3페이즈 "목줄을 쥔 월계관의 황제 <라트니>".
- 커밋·푸시는 사용자가 요청할 때만 한다. 아래 Commit 단계는 사용자가 요청했을 때만 실행한다.
- 이 프로젝트에는 테스트 어셈블리가 없다. 순수 로직 검증은 EditMode 테스트 대신 컴파일 확인 + 아래 수동 확인 절차를 쓴다.

## Review Focus

- 소리 에셋이 비어 있는 `SoundId`를 호출해도 예외 없이 무시된다(Task 3 확인).
- 같은 프레임에 같은 소리가 수십 번 호출돼도 풀이 고갈되지 않고 가장 오래된 소스를 재사용한다(Task 3).
- 이벤트를 구독한 연결 컴포넌트가 씬 전환·보스 사망 후 `OnDisable`에서 해제된다(Task 4, 5).
- 페이즈 전환 이름이 일찍 사라지는 보스(골렘 `OnEnrageStarted` 이전 사망)도 이름 표시가 안 깨진다(Task 1).
- 튜토리얼 중 일시정지/메뉴 이동 후에도 단계 상태가 어긋나지 않고, 완료 후 다시 들어가도 처음부터 진행된다(Task 7).
- 튜토리얼 허수아비가 죽거나 사라져도 단계가 막히지 않는다(Task 7).

---

## 파일 구조

- Create `Assets/_Project/Scripts/Common/SoundId.cs` — enum
- Create `Assets/_Project/Scripts/Common/SoundLibrary.cs` — ScriptableObject
- Create `Assets/_Project/Scripts/Common/AudioManager.cs` — 재생 풀
- Create `Assets/_Project/Scripts/Boss/BossSounds.cs`, `Scripts/Player/PlayerSounds.cs`, `Scripts/UI/UiSounds.cs` — 연결 컴포넌트
- Create `Assets/_Project/Scripts/Common/EffectPlayer.cs` — 파티클 풀 재생
- Create `Tools/Audio/make_sfx.py` — 합성 스크립트
- Create `Assets/_Project/Scripts/UI/TutorialDirector.cs`, `TutorialStep.cs`
- Modify `Assets/_Project/Scripts/UI/BossHealthBar.cs`, `Assets/_Project/Prefabs/StageCatalog.asset`
- Create `Assets/_Project/Audio/Sfx/*.wav`, `Assets/_Project/Prefabs/Effects/*.prefab`, `Assets/_Project/Scenes/Scene_Tutorial.unity`

---

### Task 1: 보스 이름 반영

**Files:**
- Modify: `Assets/_Project/Scripts/UI/BossHealthBar.cs` (이름 필드·핸들러 추가, 기존 `_phaseTwoName` 유지)
- Modify: `Assets/_Project/Prefabs/StageCatalog.asset` (사용자 허락 후, 스테이지 `_displayName`)

**Interfaces:**
- Consumes: `BossPhase.OnEnrageStarted: Action<float>`, `EmperorPhase.OnStageChanged: Action<EmperorStage>`, `KnightPhase.OnPhaseTwoStarted: Action`, `EmperorStage { Rounds, Emperor, Desperation }`.
- Produces: `BossHealthBar` 신규 직렬화 필드 `_phaseOneName`(string), `_phaseThreeName`(string). 기존 `_phaseTwoName` 의미 유지(흑기사·늑대 2페이즈, 골렘 격노, 황제 `Emperor` 단계).

- [ ] **Step 1: `BossHealthBar`에 필드와 구독 추가.** `[SerializeField] private string _phaseOneName`(비어 있으면 라벨 덮어쓰지 않음), `_phaseThreeName`을 추가한다. `Awake`에서 `_nameLabel != null && !string.IsNullOrEmpty(_phaseOneName)`이면 `_nameLabel.text = _phaseOneName`.
- [ ] **Step 2: 골렘 2페이즈 이름 연결.** `_bossPhase != null`이고 `_knightPhase == null && _emperorPhase == null`일 때만 `OnEnrageStarted`를 구독하는 `HandleEnrageStarted(float)`를 `OnEnable`에 추가, `OnDisable`에서 해제하고, 핸들러에서 `SetName(_phaseTwoName)`을 부른다. `SetName(string)`은 `_nameLabel != null`이고 문자열이 비어 있지 않을 때만 쓴다(기존 `HandlePhaseTwoStarted`도 이를 통해 이름을 바꾸도록 정리).
- [ ] **Step 3: 황제 단계 이름 연결.** `HandleEmperorStageChanged`에서 `Emperor`이면 `SetName(_phaseTwoName)`, `Desperation`이면 `SetName(_phaseThreeName)`(비어 있으면 `_phaseTwoName` 유지), `Rounds`이면 `SetName(_phaseOneName)`.
- [ ] **Step 4: 컴파일 확인.** MCP `read_console`로 에러 0건을 확인한다. Expected: 컴파일 에러 없음.
- [ ] **Step 5: 이름 값 입력 (사용자 허락 후).** 프리팹/씬의 `BossHealthBar` 인스펙터 값을 위 "이름 문자열"대로 채운다(골렘: 1="무너지지 않는 거신", 2="묶인 돌의 수문장 <바르니트>"; 흑기사: 1="붉은 달의 서약기사 <이든>", 2는 같은 값; 늑대: 1="달의 사냥개", 2="달을 잃은 늑대 <페른>"; 황제: 1="콜로세움의 주인", 2=3="목줄을 쥔 월계관의 황제 <라트니>"). `StageCatalog.asset` 각 `_displayName`은 1페이즈 칭호로 바꾼다. 허락이 없으면 입력 절차만 안내한다.
- [ ] **Step 6: 수동 확인(사람).** 각 보스 씬에서 HP 바 이름이 시작 시 1페이즈 이름이고 전환 때 바뀌는지, 스테이지 선택 패널 이름이 바뀐 것을 사용자가 확인한다.
- [ ] **Step 7: Commit (요청 시).** `git add Assets/_Project/Scripts/UI/BossHealthBar.cs Assets/_Project/Prefabs/StageCatalog.asset` / `git commit -m "feat: 보스 칭호와 이름 반영"`

---

### Task 2: 소리 데이터 구조 (`SoundId`, `SoundLibrary`)

**Files:**
- Create: `Assets/_Project/Scripts/Common/SoundId.cs`
- Create: `Assets/_Project/Scripts/Common/SoundLibrary.cs`

**Interfaces:**
- Produces: `public enum SoundId` (namespace `BossRaid.Common`) with values: `None`, `PlayerSwing`, `PlayerHit`, `PlayerDodge`, `PlayerHurt`, `PlayerFlask`, `PlayerDeath`, `BossTelegraph`, `BossAttackHit`, `BossHurt`, `BossPhaseChange`, `BossDeath`, `BossSlam`, `BossRoar`, `Lightning`, `WolfHowl`, `CrowdCheer`, `CrowdMurmur`, `CrowdSilence`, `UiSelect`, `UiConfirm`, `StageClear`, `VoiceBossIntro`, `VoiceBossPhase`, `VoiceBossDeath`.
- Produces: `public class SoundLibrary : ScriptableObject` with `public bool TryGet(SoundId id, out AudioClip clip, out float volume, out float pitch)`; 항목은 `[Serializable] struct Entry { SoundId id; AudioClip[] clips; float volume = 1; Vector2 pitchRange = (0.95, 1.05); }`. 클립이 비었거나 id 없음이면 `false`를 반환한다. 메뉴 `CreateAssetMenu(menuName = "BossRaid/Sound Library")`.

- [ ] **Step 1: 파일 2개 작성.** 위 시그니처대로. 내부는 `Awake`/`OnEnable`에서 `Dictionary<SoundId, Entry>`를 한 번 빌드(`OnValidate`에서 무효화)하고 `TryGet`은 딕셔너리 조회 + `Random.Range` 클립 선택.
- [ ] **Step 2: 컴파일 확인.** `read_console` 에러 0건.
- [ ] **Step 3: Commit (요청 시).** `git add Assets/_Project/Scripts/Common/SoundId.cs Assets/_Project/Scripts/Common/SoundLibrary.cs` / `git commit -m "feat: 소리 ID와 SoundLibrary"`

---

### Task 3: `AudioManager`

**Files:**
- Create: `Assets/_Project/Scripts/Common/AudioManager.cs`

**Interfaces:**
- Consumes: `SoundLibrary.TryGet`, `SoundId` (Task 2).
- Produces: `public class AudioManager : MonoBehaviour` — `public static AudioManager Instance { get; }`(없으면 null), `public void Play(SoundId id)`, `public void Play(SoundId id, Vector3 position)`. `[SerializeField] SoundLibrary _library; [SerializeField, Min(1)] int _poolSize = 16; [SerializeField] float _spatialBlend = 0.8f`.

- [ ] **Step 1: 구현.** `Awake`에서 `_poolSize`개의 자식 `AudioSource`를 만들고(`playOnAwake=false`) 캐싱한다. `Instance`는 `OnEnable`에 설정, `OnDisable`에서 자기 자신이면 해제. `Play`: `Instance`나 `_library`가 없거나 `TryGet`이 false면 조용히 반환. 유휴 소스를 찾고 없으면 `time`이 가장 오래된 소스를 재사용(라운드로빈 인덱스 사용). 위치 없는 `Play(id)`는 `spatialBlend=0`.
- [ ] **Step 2: 컴파일 확인.** `read_console` 에러 0건.
- [ ] **Step 3: 호출 가능 확인(사람, 씬 허락 후).** 씬에 빈 오브젝트 `AudioManager`를 만들어 컴포넌트와 라이브러리를 연결(사용자 허락 필요). 임시 클립 하나를 `UiSelect`에 넣고 에디터 플레이 중 인스펙터 우클릭 `ContextMenu("Test Play")`로 한 번 울리는 것을 사용자가 확인한다(`ContextMenu`는 개발용으로 두고 커밋 전에 제거).
- [ ] **Step 4: Commit (요청 시).** `git add Assets/_Project/Scripts/Common/AudioManager.cs` / `git commit -m "feat: AudioManager 풀 재생"`

---

### Task 4: 효과음 합성과 임포트

**Files:**
- Create: `Tools/Audio/make_sfx.py`
- Create: `Assets/_Project/Audio/Sfx/*.wav` (스크립트 출력)

**Interfaces:**
- Produces: 파일명이 `SoundId`와 1:1인 WAV(16-bit mono 44.1kHz): `PlayerSwing.wav, PlayerHit.wav, PlayerDodge.wav, PlayerHurt.wav, PlayerFlask.wav, PlayerDeath.wav, BossTelegraph.wav, BossAttackHit.wav, BossHurt.wav, BossPhaseChange.wav, BossDeath.wav, BossSlam.wav, BossRoar.wav, Lightning.wav, WolfHowl.wav, CrowdCheer.wav, CrowdMurmur.wav, CrowdSilence.wav, UiSelect.wav, UiConfirm.wav, StageClear.wav`. 실행: `python Tools/Audio/make_sfx.py <출력 폴더>`. 같은 입력이면 같은 출력(시드 고정).

- [ ] **Step 1: 스크립트 작성.** 표준 라이브러리만 사용. 노이즈/사인 합성 + 엔벨로프 + 간단한 필터로 위 21개를 만든다(스윙=필터 노이즈 스윕, 타격=짧은 노이즈+저음 사인 감쇠, 번개=노이즈 버스트+저음, 하울=피치 곡선 사인, 환호=여러 겹 노이즈, UI=짧은 사인 비프 등). 클리핑이 없도록 정규화(피크 0.9). 상단 주석에 "임시 품질 합성음, 교체 가능"을 한 줄 적는다.
- [ ] **Step 2: 실행.** `python Tools/Audio/make_sfx.py Assets/_Project/Audio/Sfx` / Expected: 21개 파일 생성, 종료 코드 0. `ls Assets/_Project/Audio/Sfx | wc -l` 이 21.
- [ ] **Step 3: 길이·피크 점검.** 같은 스크립트에 `--check` 옵션을 추가해 각 파일의 길이(0.05~4초)와 피크(≤1.0)를 출력한다. `python Tools/Audio/make_sfx.py Assets/_Project/Audio/Sfx --check` / Expected: 모든 파일 `OK`.
- [ ] **Step 4: Unity 임포트와 라이브러리 채우기.** MCP `refresh_unity` 후 `SoundLibrary` 에셋(`Assets/_Project/Prefabs/SoundLibrary.asset`)을 만들어 id별 클립을 연결한다(에셋 생성은 허락 후). `read_console`에 임포트 에러가 없는지 확인한다.
- [ ] **Step 5: 청취 확인(사람).** 사용자가 몇 개를 들어 보고 교체가 필요한 소리를 알려 준다. 필요하면 무료 에셋 링크 목록(`docs/superpowers/notes/free-audio-assets.md`, 라이선스 표기 포함)을 별도로 작성해 전달한다.
- [ ] **Step 6: Commit (요청 시).** `git add Tools/Audio/make_sfx.py Assets/_Project/Audio/Sfx Assets/_Project/Prefabs/SoundLibrary.asset` / `git commit -m "feat: 합성 효과음과 SoundLibrary"`

---

### Task 5: 보스 소리 연결 (`BossSounds`)

**Files:**
- Create: `Assets/_Project/Scripts/Boss/BossSounds.cs`

**Interfaces:**
- Consumes: `AudioManager.Instance.Play(SoundId, Vector3)`, `Health.OnDamaged: Action<int,Vector3>`, `Health.OnDeath`, `BossPhase.OnEnrageStarted`, `KnightPhase.OnPhaseTwoStarted`, `EmperorPhase.OnStageChanged`, `EmperorPhase.OnBalconyJudgment`.
- Produces: `public class BossSounds : MonoBehaviour` — `[SerializeField] Health _health; BossPhase _bossPhase; KnightPhase _knightPhase; EmperorPhase _emperorPhase;`(필요한 것만 연결), 공개 메서드 `public void PlayTelegraph()`, `PlaySlam()`, `PlayRoar()`(패턴/애니메이션 쪽 UnityEvent에서 부를 수 있게).

- [ ] **Step 1: 구현.** `OnEnable`에서 `_health.OnDamaged` → `BossHurt`(위치=hitPoint, 피격 소리 최소 간격 `_hurtCooldown` 인스펙터), `OnDeath` → `BossDeath`, 연결된 페이즈 이벤트 → `BossPhaseChange`(+`BossRoar`), 황제 `OnBalconyJudgment` → `CrowdCheer`. `OnDisable`에서 모두 해제. null 필드는 건너뛴다.
- [ ] **Step 2: 컴파일 확인.** `read_console` 에러 0건.
- [ ] **Step 3: 연결 (사용자 허락 후).** 보스 프리팹 4종에 컴포넌트를 붙이고 필드를 연결한다. 허락이 없으면 절차만 안내한다.
- [ ] **Step 4: 수동 확인(사람).** 각 보스를 때릴 때 피격음, 페이즈 전환 소리, 사망 소리가 나는지 사용자가 확인한다. 보스 사망·씬 재시작 후 콘솔에 `MissingReference`가 없는지 확인한다.
- [ ] **Step 5: Commit (요청 시).** `git add Assets/_Project/Scripts/Boss/BossSounds.cs` / `git commit -m "feat: BossSounds 연결"`

---

### Task 6: 플레이어·UI 소리 연결와 이펙트

**Files:**
- Create: `Assets/_Project/Scripts/UI/UiSounds.cs`
- Create: `Assets/_Project/Scripts/Common/EffectPlayer.cs`
- (사용자 확인 후) Create: `Assets/_Project/Scripts/Player/PlayerSounds.cs`

**Interfaces:**
- Consumes: `PlayerCombat.OnAttackStarted: Action<AttackData,int>`, `PlayerCombat.OnHit: Action<AttackData,IDamageable>`, `PlayerController.OnDodgeStarted: Action<float>`, `PlayerFlask.OnDrinkStarted: Action<float>`, `Health.OnDamaged/OnDeath`(플레이어 Health).
- Produces: `public class EffectPlayer : MonoBehaviour` — `public void Play(int effectIndex, Vector3 position)`; `[SerializeField] ParticleSystem[] _prefabs; [SerializeField, Min(1)] int _poolPerEffect = 6;` 시작 시 풀을 만들고 `Play`는 비활성 인스턴스를 재사용(없으면 가장 오래된 것). `UiSounds`는 `Button.onClick`에 `UiConfirm`을 연결하는 `public void PlayConfirm()`, `PlaySelect()`.

- [ ] **Step 1: `UiSounds`·`EffectPlayer` 구현.** 각각 위 시그니처대로. `EffectPlayer`는 `Update`에서 아무 것도 하지 않는다.
- [ ] **Step 2: 컴파일 확인.** `read_console` 에러 0건.
- [ ] **Step 3: 개발자 A 폴더 확인.** `PlayerSounds`는 `Scripts/Player`에 들어가므로 사용자에게 "개발자 A와 합의됐는지" 묻고, 확인 전에는 파일을 만들지 않는다. 확인되면 위 이벤트를 구독해 `PlayerSwing/PlayerHit/PlayerDodge/PlayerFlask/PlayerHurt/PlayerDeath`를 재생하는 `PlayerSounds`를 작성하고 `OnDisable`에서 해제한다.
- [ ] **Step 4: 파티클 프리팹 4종 (허락 후).** `Assets/_Project/Prefabs/Effects/`에 타격 불꽃, 먼지, 번개, 금빛 가루 파티클 프리팹을 만들고 `EffectPlayer._prefabs`에 연결한다(풀링 대상 표시: 프리팹 주석에 한 줄).
- [ ] **Step 5: 수동 확인(사람).** 공격/타격/구르기/피격/플라스크 소리와 타격 이펙트를 사용자가 확인한다.
- [ ] **Step 6: Commit (요청 시).** 변경한 파일만 `git add`하고 `git commit -m "feat: 플레이어·UI 소리와 이펙트 재생"`

---

### Task 7: 튜토리얼 디렉터

**Files:**
- Create: `Assets/_Project/Scripts/UI/TutorialStep.cs`
- Create: `Assets/_Project/Scripts/UI/TutorialDirector.cs`

**Interfaces:**
- Consumes: `PlayerCombat.OnAttackStarted`, `PlayerController.OnDodgeStarted`, `PlayerFlask.OnDrinkStarted`, `PlayerController.MoveInput`, `LockOn`(락온 상태를 읽을 공개 프로퍼티가 없으면 사용자에게 알리고 해당 단계는 "락온 키 입력 감지"로 대체), `StageProgress`, `ScreenFade`(기존 API 확인 후 사용).
- Produces: `[Serializable] public class TutorialStep { string instruction; TutorialAction action; int requiredCount; }`, `public enum TutorialAction { Move, LockOn, Attack, Dodge, DrinkFlask }`. `public class TutorialDirector : MonoBehaviour` — `[SerializeField] TutorialStep[] _steps; Text _instructionLabel; string _nextSceneName = "Scene_Lobby"; float _stepDelay = 1f; float _moveRequiredSeconds = 2f`. 완료 시 `StageProgress`에 튜토리얼 완료를 저장하는 `public static class TutorialProgress { public static bool IsDone { get; } public static void MarkDone(); public static void Reset(); }`를 `TutorialStep.cs`와 같은 폴더의 `TutorialProgress.cs`로 둔다(PlayerPrefs 키 `BossRaid.TutorialDone`).

- [ ] **Step 1: `TutorialProgress` 작성.** 위 시그니처대로. `Reset()`은 키를 0으로 쓴다.
- [ ] **Step 2: `TutorialDirector` 작성.** `Start`에서 코루틴 `RunSteps()` 시작. 각 단계는 해당 이벤트(또는 이동은 `MoveInput.sqrMagnitude > 0`인 누적 시간)를 구독해 `requiredCount`/`_moveRequiredSeconds`를 채우면 구독을 해제하고 `_stepDelay` 뒤 다음 단계로 간다. 마지막에 `TutorialProgress.MarkDone()` 후 페이드 → `SceneManager.LoadScene(_nextSceneName)`. `OnDisable`에서 남은 구독을 모두 해제한다. 지시 문구 갱신은 단계 전환 때만(폴링 금지, 문자열 `+` 금지: 문구는 `_steps[i].instruction` 그대로).
- [ ] **Step 3: 허수아비가 사라져도 막히지 않게 한다.** 공격 단계 통과 조건은 허수아비 피격이 아니라 `OnAttackStarted` 횟수로 한다.
- [ ] **Step 4: 컴파일 확인.** `read_console` 에러 0건.
- [ ] **Step 5: Commit (요청 시).** `git add Assets/_Project/Scripts/UI/TutorialStep.cs Assets/_Project/Scripts/UI/TutorialProgress.cs Assets/_Project/Scripts/UI/TutorialDirector.cs` / `git commit -m "feat: TutorialDirector와 진행 저장"`

---

### Task 8: `Scene_Tutorial` 구성과 진입 연결

**Files:**
- Create: `Assets/_Project/Scenes/Scene_Tutorial.unity` (사용자 허락 후)
- Modify: `Assets/_Project/Scripts/UI/TitleMenu.cs` 또는 로비 진입 UI(진입 위치는 사용자에게 확인), `Assets/_Project/Scripts/UI/LobbyReturn.cs`는 변경하지 않는다.

**Interfaces:**
- Consumes: `TutorialDirector`, `TutorialProgress.IsDone` (Task 7), 기존 플레이어 프리팹, 기존 `Health`.
- Produces: 씬 `Scene_Tutorial`(Build Settings 등록 포함), 처음 시작 시 튜토리얼 제안: `TutorialProgress.IsDone == false`이면 시작 버튼이 튜토리얼 제안 UI를 띄우고 스킵 가능, 이후에는 메뉴의 "튜토리얼" 항목으로 언제든 입장.

- [ ] **Step 1: 사용자 허락 확인.** 씬 생성·플레이어 배치·Build Settings 변경을 사용자에게 묻는다. 허락이 없으면 절차(작은 경기장 바닥/벽, 플레이어 프리팹, `Health`가 있고 반격 없는 허수아비, `TutorialDirector`, 자막 `Text`, `AudioManager`)만 문서로 남긴다.
- [ ] **Step 2: 씬 구성 (허락 시, MCP).** 위 오브젝트를 배치하고 `_steps`를 채운다: Move(2초) → LockOn(1회) → Attack(3회) → Dodge(2회) → DrinkFlask(1회), 문구는 한국어 한 문장씩.
- [ ] **Step 3: 진입 연결.** 진입 지점에서 `TutorialProgress.IsDone`을 읽어 처음에는 "튜토리얼을 하시겠습니까? 예/건너뛰기"를 보여 준다. 건너뛰면 `TutorialProgress.MarkDone()` 후 기존 흐름. 컴파일을 `read_console`로 확인한다.
- [ ] **Step 4: 수동 확인(사람).** 새 PlayerPrefs 상태에서 안내가 뜨고, 단계마다 통과되고, 완료 후 로비로 가고, 두 번째부터는 제안이 뜨지 않으며 메뉴에서 다시 들어갈 수 있는지, 중간에 일시정지·메뉴 이동 후 다시 들어가면 처음부터인지 사용자가 확인한다.
- [ ] **Step 5: Commit (요청 시).** 변경한 파일만 `git add`하고 `git commit -m "feat: 튜토리얼 씬과 진입 연결"`

---

## Self-Review

- 스펙 커버리지: 이름(Task 1), 소리 구조(2·3), 합성음·보이스 자리(4, `VoiceBoss*` ID는 Task 2), 보스·플레이어·UI 연결과 이펙트(5·6), 튜토리얼(7·8). 엔딩·보이스 음원은 비목표라 계획에 없다.
- 타입 일관성: `SoundId`/`SoundLibrary.TryGet`/`AudioManager.Play` 시그니처는 Task 2~6에서 동일하다. `TutorialProgress`는 Task 7에서 정의하고 Task 8에서 사용한다.
- 이름 문자열은 Global Constraints의 값과 Task 1 Step 5가 일치한다.
- 비례: 계획은 코드 본문을 쓰지 않고 시그니처와 확인 절차만 둔다.
