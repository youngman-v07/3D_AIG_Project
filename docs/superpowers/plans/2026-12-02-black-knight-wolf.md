# 흑기사와 하얀 늑대 구현 계획

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 전용 테스트 씬에서 처음부터 끝까지 클리어할 수 있는 흑기사·하얀 늑대 → 검은 늑대 보스전을 임시 모델로 만든다.

**Architecture:** 보스 본체 하나(`Health`, `BossController`)가 `KnightPhase`의 지시로 몸과 패턴 목록을 바꾼다. 하얀 늑대는 `IDamageable`을 직접 구현하는 별도 오브젝트다. 예고 표시·판정·겹침 방지는 새 공통 부품으로 만들어 모든 새 패턴이 함께 쓴다. 컷신의 순서는 Boss가, 카메라·입력 차단·하늘은 UI가 이벤트를 구독해 맡는다.

**Tech Stack:** Unity 6.3 LTS(6000.3.x), URP, Input System, NavMesh, Unity MCP(컴파일·씬 작업).

**Spec:** `docs/superpowers/specs/2026-12-02-black-knight-wolf-design.md`

**범위 밖:** 설계의 6단계(블렌더 모델링·모션)는 단계별 렌더 비교가 필요해 이 계획이 끝난 뒤 별도 설계로 진행한다.

## Global Constraints
- 네임스페이스 `BossRaid.Boss` / `BossRaid.UI`. private 필드 `_camelCase` + `[SerializeField]`, public 필드 금지.
- 매직 넘버 금지: 설계의 수치는 모두 `[SerializeField]` 초기값.
- `Update`에서 `GetComponent`/`Find`/문자열 연결 금지. 지연 처리는 코루틴. 이벤트 구독은 `OnDisable`에서 해제. 주석은 "왜"만.
- `IDamageable`, `Health`, `GameManager`, `Scripts/Player/` 는 수정하지 않는다. 골렘 씬(`Scene_BossTest`)의 동작은 그대로여야 한다.
- 새 보스 스크립트는 `Assets/_Project/Scripts/Boss/Knight/`, 연출은 `Assets/_Project/Scripts/UI/`.
- 보스·늑대 몸은 `Boss` 레이어. 공격은 `_targetMask`(Player 레이어), 한 번의 타격은 대상당 1회.
- 예고: 흐린 범위 alpha 0.2 + 0에서 차오르는 채움 alpha 0.6, 바닥 0.02m(채움은 +0.01m), 기존 예고 머티리얼을 `MaterialPropertyBlock`의 `_Color`로 칠한다.
- 새 패턴은 `BossMotion`을 참조하지 않는다.
- 플레이어 피격 무적 0.6초: 같은 패턴의 연속 타격 간격은 0.65초 이상.
- 한 번에 파일 1~2개 수정 → MCP `read_console`로 컴파일 에러 0 확인 후 다음. 한 번에 파일 5개 이상 생성하지 않는다.
- 씬 생성, 오브젝트 추가·삭제, 프리팹 생성, ProjectSettings 변경은 하기 전에 사용자에게 묻는다.
- `Debug.Log`는 남기지 않는다. 커밋·푸시는 사용자가 요청할 때만.
- 테스트: 스크립트가 `Assembly-CSharp`에 있어 자동 테스트가 없다. 각 Task의 검증은 (1) 컴파일 에러 0, (2) MCP `execute_code`로 값·연결 확인, (3) 사람의 플레이 체크리스트. "동작한다"고 단정하지 않는다.

## Review Focus
- 전환 기준(1500)을 크게 넘기는 한 타: 컷신은 정확히 한 번, 남은 HP가 검은 늑대에게 그대로 이어져야 한다(Task 10).
- 늑대가 예고 중 기절: 늑대 예고가 사라지고 예고 겹침 잠금이 풀려 기사가 계속 공격해야 한다(Task 6).
- 어떤 패턴이든 중간에 끊김(플레이어 사망, 보스 사망): 예고·투사체·분신이 남지 않고 몸이 보이는 상태로 돌아와야 한다(Task 7, 14, 15, 16).
- 구르기나 콤보 도중 컷신 시작: 끝난 뒤 플레이어가 무적·기울어진 자세·느린 시간에 갇히지 않아야 한다(Task 11).
- 컷신 건너뛰기·재시작: 건너뛰어도 끝 상태가 같고, 재시작하면 하늘이 원래대로여야 한다(Task 11, 12).

## 파일 구성

| 파일 | 책임 |
|---|---|
| `Knight/GroundTelegraph.cs` | 원·부채꼴·띠·링 예고 그리기 |
| `Knight/HitArea.cs` | 범위 판정(대상당 1회) |
| `Knight/TelegraphGate.cs` | 예고 겹침 방지 잠금 |
| `Knight/GatedPattern.cs` | 새 보스 패턴의 공통 기반 |
| `Knight/KnightComboPattern.cs`, `KnightWavePattern.cs`, `CrescentWave.cs`, `KnightLeapPattern.cs`, `KnightJointPattern.cs` | 기사 공격 |
| `Knight/WolfCompanion.cs`, `WolfAttack.cs`, `WolfChargeAttack.cs`, `WolfPounceAttack.cs`, `WolfStaggerGauge.cs` | 하얀 늑대 |
| `Knight/KnightPhase.cs` | 전환 조건, 컷신 순서, 몸·패턴 교체 |
| `Knight/WolfTripleChargePattern.cs`, `WolfBladeComboPattern.cs`, `ShadowPouncePattern.cs`, `ShadowCloneChargePattern.cs`, `EclipseHowlPattern.cs` | 검은 늑대 |
| `UI/KnightCutscene.cs` | 컷신 카메라, 입력 차단, 건너뛰기 |
| `UI/RedMoonSky.cs` | 붉은 달 하늘 |

---

### Task 1: 기존 컨트롤러 확장

**Files:** Modify `Scripts/Boss/BossPattern.cs`, `Scripts/Boss/BossController.cs`

**Interfaces (Produces):**
- `BossPattern`: `public virtual bool IsAvailable => true;`
- `BossController`: `public void SetPatterns(BossPattern[] patterns, BossPattern first = null);` `public void SetPatternInterval(float interval);`

- [ ] **Step 1:** `IsAvailable` 추가. `PickRandomPattern`은 쓸 수 없는 패턴을 후보에서 뺀다. 최소 거리 때문에 후보가 없을 때의 대체 선택도 쓸 수 있는 것 중에서만 한다. 하나도 없으면 `null`을 돌려주고 `Chase`는 추적만 한다. 골라 둔 `_nextPattern`이 쓸 수 없게 되면 다시 고른다.
- [ ] **Step 2:** `SetPatterns`는 목록을 바꾸고 `_nextPattern`, `_lastPatternIndex`, `_sameInRow`를 초기화한다. `first`는 다음 한 번만 무조건 고른다(그 패턴의 `AttackRange` 안까지 다가간 뒤 실행). `Awake`의 `GetComponents` 기본값은 유지한다.
- [ ] **Step 3:** 컴파일 에러 0.
- [ ] **Step 4 (사람):** `Scene_BossTest`에서 골렘이 전처럼 추적·공격·소환·광폭화하는지 확인.

### Task 2: 예고·판정·겹침 방지 부품

**Files:** Create `Knight/GroundTelegraph.cs`, `Knight/HitArea.cs` → 컴파일 → `Knight/TelegraphGate.cs`, `Knight/GatedPattern.cs`

**Interfaces (Produces):**
- `GroundTelegraph : MonoBehaviour` (외곽·채움 `MeshRenderer` 2개, 메시는 실행 중 생성하고 `OnDestroy`에서 해제)
  - `void ShowCircle(Vector3 center, float radius)`
  - `void ShowSector(Vector3 origin, float yaw, float radius, float angle)`
  - `void ShowStrip(Vector3 origin, Vector3 direction, float width, float length)`
  - `void ShowRing(Vector3 center, float radius, float width)`
  - `void SetFill(float t)` (0~1), `void Hide()`, `IEnumerator Fill(float duration)` (선형)
- `static class HitArea`: `void Circle(Vector3 center, float radius, LayerMask mask, int damage, HashSet<IDamageable> alreadyHit)`, `void Sector(Vector3 origin, Vector3 forward, float radius, float angle, LayerMask mask, int damage, HashSet<IDamageable> alreadyHit)`. 판정 방식은 `SwingPattern.ApplyDamage`와 같다(버퍼는 재사용).
- `TelegraphGate : MonoBehaviour`: `bool IsFree`, `IEnumerator Acquire(object owner)`, `void Release(object owner)`(주인이 아니면 무시)
- `abstract GatedPattern : BossPattern`: `[SerializeField] TelegraphGate Gate`, `LayerMask TargetMask`(protected 프로퍼티), `protected void FaceFlat(Vector3 point)`, `public override void Cancel()` → `protected virtual void Cleanup()` 호출 후 `Gate.Release(this)`

- [ ] **Step 1:** 위 4개 작성. 패턴은 첫 예고 전에 `Gate.Acquire`하고 마지막 예고가 끝나면 `Release`한다(빈틈 동안에는 잡지 않는다). 두 파일마다 컴파일 에러 0.

### Task 3: 테스트 씬과 연속 베기

**Files:** Create `Knight/KnightComboPattern.cs`, `Knight/PlaceholderSword.cs`; 씬 `Scenes/Scene_KnightTest.unity`; 프리팹 `Prefabs/Telegraph.prefab`

**Interfaces:**
- Consumes: Task 2 전부.
- Produces: `PlaceholderSword : MonoBehaviour`: `void Windup(float duration)`, `void Strike()`, `void Rest()` (임시 검 피벗을 돌려 자세만 보여 준다). `KnightComboPattern : GatedPattern`.

- [ ] **Step 1:** 스크립트 작성, 컴파일 에러 0. 값: 타격 3번, 예고 0.8 / 0.7 / 1.2초, 부채꼴 120도 반경 4.5 / 4.5 / 5.5m, 데미지 15 / 15 / 30, `AttackRange` 4, 빈틈 1.8. 예고마다 방향을 새로 잡고 예고 중에는 고정한다.
- [ ] **Step 2 (사용자 확인 후):** `Scene_BossTest`를 복제해 `Scene_KnightTest`를 만들고 골렘과 골렘 전용 예고·UI 연결을 뺀다. `KnightBoss`(Health 3000, NavMeshAgent 속도 3·반경 0.9, `BossController` 간격 2.5, `TelegraphGate`) + 자식 `KnightBody`(상자 몸 + 검, `Boss` 레이어). `GameManager`, HP 바, `BossHitFlash`, 일시정지·시작 연출의 보스 참조를 새 보스로 연결한다.
- [ ] **Step 3 (사용자 확인 후):** `Scene_KnightTest`를 Build Settings에 추가한다. `GameManager.Restart`가 `buildIndex`로 다시 불러오므로 없으면 재시작이 안 된다.
- [ ] **Step 4:** `execute_code`로 HP 3000, 레이어, `GameManager` 참조 확인.
- [ ] **Step 5 (사람):** 3타의 박자를 읽고 구를 수 있는지, 2·3타가 각각 맞는지, 보스를 때리면 HP가 줄고 R 재시작이 되는지.

### Task 4: 검기

**Files:** Create `Knight/CrescentWave.cs`, `Knight/KnightWavePattern.cs`; 프리팹 `Prefabs/CrescentWave.prefab`(확인 후)

**Interfaces (Produces):**
- `CrescentWave : MonoBehaviour`: `void Launch(Vector3 from, Vector3 direction, Action<CrescentWave> onFinished)`. 폭 3m 상자 훑기(`Physics.BoxCast`), 속도 18, 최대 30m, 데미지 20, 벽에서 소멸. 풀링 대상(구조는 `StraightProjectile`과 같다).
- `KnightWavePattern : GatedPattern`: `public IEnumerator FireWave(Transform target)`(잠금 없이 띠 예고 1.0초 후 발사), `public void ClearProjectiles()`. `MinRange` 8, `AttackRange` 25, 빈틈 1.2, 풀 크기 3.

- [ ] **Step 1:** 작성, 컴파일 에러 0. **Step 2:** 씬 연결(확인 후).
- [ ] **Step 3 (사람):** 8m 안에서는 안 쓰는지, 띠 밖이면 안 맞는지, 벽에서 사라지는지.

### Task 5: 도약 내려찍기

**Files:** Create `Knight/KnightLeapPattern.cs`

**Interfaces:** `KnightLeapPattern : GatedPattern`. 값: `AttackRange` 18, 원 반경 4, 예고 1.3, 데미지 30, 빈틈 2.0, 점프 높이 4.

- [ ] **Step 1:** 착지점 = 예고 시작 시점의 플레이어 위치를 `NavMesh.SamplePosition`으로 보정. 채움이 끝나는 순간 착지·판정. 몸은 `NavMeshAgent.Move`(수평) + `baseOffset`(높이). `Cleanup`에서 `baseOffset` 복원. 컴파일 에러 0.
- [ ] **Step 2 (사람):** 원이 꽉 차는 순간 착지하는지, 빈틈 동안 때릴 수 있는지. 도약 중에 죽여도 몸이 공중에 남지 않는지.

### Task 6: 하얀 늑대 본체와 기절

**Files:** Create `Knight/WolfCompanion.cs`, `Knight/WolfAttack.cs` → 컴파일 → `Knight/WolfStaggerGauge.cs`

**Interfaces (Produces):**
- `abstract WolfAttack : MonoBehaviour`: `abstract IEnumerator Execute(Transform target)`, `virtual void Cancel()`
- `WolfCompanion : MonoBehaviour, IDamageable`:
  - `bool CanAct`(기절·정지·공격·예약 중이 아님), `bool IsStaggered`, `bool IsIdle`(공격 중 아님)
  - `event Action<float> OnStaggerGaugeChanged`(0~1), `event Action<bool> OnStaggerChanged`
  - `bool TryReserve(Action onStaggered)`, `void EndReserve()`
  - `void StandDown()`(진행 중 공격은 끝내고 새 공격을 안 함, 기절이면 즉시 일어남), `void Vanish()`
- `WolfStaggerGauge : MonoBehaviour`: 머리 위 작은 막대(`M_MinionBarBg`/`M_MinionBarFill`), 위 이벤트 구독.

- [ ] **Step 1:** 값: 이동 7m/s, 반경 0.8, 플레이어 주위 8~12m를 돎, 공격 간격 6초, 누적 160 → 기절 6초, 기절 중 누적 안 함, 끝나면 0. 공격 목록은 `GetComponents<WolfAttack>()`에서 무작위. 공격 전 `TelegraphGate.Acquire`.
- [ ] **Step 2:** 기절하면 진행 중 공격 코루틴 중단 → `Cancel()` → 잠금 해제. `GameManager.OnGameEnded`에서도 같은 정리 후 정지. 컴파일 에러 0.
- [ ] **Step 3 (사용자 확인 후):** 씬에 `WhiteWolf`(상자 몸, `Boss` 레이어, `Health` 없음) 배치.
- [ ] **Step 4 (사람):** 때리면 게이지가 차고 160에서 쓰러지는지, 6초 뒤 일어나는지, 보스 HP는 안 줄는지.

### Task 7: 늑대 돌진과 뒤 덮치기

**Files:** Create `Knight/WolfChargeAttack.cs`, `Knight/WolfPounceAttack.cs`

**Interfaces:** `WolfChargeAttack : WolfAttack`, `public IEnumerator ChargeFrom(Transform target)`(위치 잡기 없이 예고+돌진, 협공용). 돌진: 18m, 22m/s, 폭 2m, 띠 0.9초, 데미지 15, 벽까지 길이는 `ChargePattern.MeasureChargeDistance` 방식. 덮치기: 플레이어 뒤 6m로 이동 → 원 반경 2.5, 0.8초 → 도약 착지, 데미지 15.

- [ ] **Step 1:** 작성, 컴파일 에러 0. **Step 2:** 씬 연결(확인 후).
- [ ] **Step 3 (사람):** 기사 예고와 늑대 예고가 겹쳐 시작하지 않는지, 예고 중 기절시키면 예고가 사라지고 기사가 계속 공격하는지, 돌진 중 플레이어가 죽어도 띠가 안 남는지.

### Task 8: 협공

**Files:** Create `Knight/KnightJointPattern.cs`

**Interfaces:** Consumes `WolfCompanion.TryReserve/EndReserve`, `WolfChargeAttack.ChargeFrom`, `KnightWavePattern.FireWave`. `IsAvailable => wolf.CanAct`. `AttackRange` 25, 빈틈 1.5.

- [ ] **Step 1:** 잠금 1개를 잡고, 늑대를 "플레이어 기준 기사와 90도 방향 8m"로 보낸 뒤 돌진 시작. 돌진 발진 0.7초 뒤에 검기가 발사되도록 `FireWave`를 겹쳐 시작한다(발사 시각 = 돌진 예고 0.9 + 0.7, 검기 예고 1.0). 늑대가 기절하면 늑대 몫만 끊고 검기는 계속. `StartCoroutine`으로 겹쳐 돌린 코루틴은 `Cleanup`에서 직접 멈춘다. 컴파일 에러 0.
- [ ] **Step 2 (사람):** 두 번 나눠 피할 수 있는지, 기절 중에는 협공이 안 나오는지.

### Task 9: 검은 늑대 3연속 돌진

**Files:** Create `Knight/WolfTripleChargePattern.cs`

**Interfaces:** `WolfTripleChargePattern : GatedPattern`. 3회, 각 30m, 28m/s, 폭 4m, 띠 0.9 / 0.6 / 0.6초, 각 데미지 22, `AttackRange` 60, 빈틈 2.5, 마지막 뒤 4m 감속 미끄러짐.

- [ ] **Step 1:** 작성(매번 방향 새로 잡기, 대상 기록은 돌진마다 초기화), 컴파일 에러 0. 씬 확인은 Task 10에서.

### Task 10: 전환(몸·패턴 교체)

**Files:** Create `Knight/KnightPhase.cs`; Modify `UI/BossHealthBar.cs`

**Interfaces (Produces):**
- `enum CutsceneStep { KnightFalls, Orb, Emerge, Howl, TakeSword }`
- `KnightPhase : MonoBehaviour`: `event Action<bool> OnCutsceneStarted`(건너뛸 수 있는지), `event Action<CutsceneStep, float> OnStepStarted`, `event Action OnCutsceneFinished`, `event Action OnPhaseTwoStarted`, `void RequestSkip()`
- `BossHealthBar`: `[SerializeField] KnightPhase _knightPhase`(없으면 무시), 이름 라벨과 2페이즈 이름·채움 색.

- [ ] **Step 1:** `Start`에서 `SetPatterns(1페이즈 목록)`. `Health.OnDamaged`에서 HP ≤ 50%면 한 번만: 무적 → `Hold()` + `wolf.StandDown()` → 둘 다 끝나길 대기 → `ClearProjectiles` → 단계 이벤트를 1.5 / 2.0 / 1.5 / 2.0 / 1.5초 간격으로 발생(연출은 Task 11) → 기사 몸 끄고 검은 늑대 몸 켜기, `wolf.Vanish()`, 에이전트 반경 2.0·속도 6, 간격 2.0 → `SetPatterns(2페이즈 목록, 3연속 돌진)` → 무적 해제 → `Resume()`. 게임이 끝나면 코루틴 중단. 컴파일 에러 0.
- [ ] **Step 2:** HP 바 교체 추가, 컴파일 에러 0.
- [ ] **Step 3 (사용자 확인 후):** `BlackWolfBody`(상자 몸, `Boss` 레이어, 처음 꺼 둠)와 검 배치. `BossHitFlash._renderers`에 두 몸을 모두 넣는다.
- [ ] **Step 4:** `execute_code`로 플레이 중 `TakeDamage(1600)` 한 번 → HP 1400, 전환 1회, 이후 1400에서 이어지는지 확인.
- [ ] **Step 5 (사람):** 공격 중에 기준을 넘기면 그 공격은 끝까지 나오고 전환되는지, 첫 공격이 3연속 돌진인지.

### Task 11: 컷신, 밀쳐내기, 건너뛰기

**Files:** Modify `Knight/KnightPhase.cs`; Create `UI/KnightCutscene.cs`

**Interfaces:** Consumes Task 10 이벤트. `KnightCutscene`: `Behaviour[] _blocked`(`PlayerController`, `PlayerCombat`, `ThirdPersonCamera`, `PauseMenu`), 단계별 카메라 위치 `Transform[]`, `Key _skipKey = Key.Space`.

- [ ] **Step 1 (`KnightPhase`):** 단계별 연출 — 기사는 중앙 쪽 지점으로 옮겨 쓰러지고 검이 꽂힘, 중앙에 검은 구체, 늑대와 검은 기운이 빨려 듦, 구체가 깨지며 검은 늑대, 하울링 충격파 링, 검을 뭄. 컷신 동안 플레이어 `Health.SetInvincible(true)`, 끝나면 false.
- [ ] **Step 2:** 밀쳐내기: 하울링 단계에서 아레나 중앙 반대 방향으로 플레이어 `CharacterController.Move`, 속도 40m/s, `CollisionFlags.Sides` 또는 2.0초에 정지. 데미지 없음.
- [ ] **Step 3:** 건너뛰기: `static bool`로 본 적이 있는지 기억. `RequestSkip` 시 플레이어를 중앙 반대 방향 벽 앞(`CharacterController`를 끄고 옮긴 뒤 켬)에 두고 끝 상태를 만든다. 컴파일 에러 0.
- [ ] **Step 4 (`KnightCutscene`):** 시작 때 `_blocked`를 끄고 카메라를 옮김, 끝나면 복원. `OnDisable`·게임 종료에서도 복원. 컴파일 에러 0. 씬 연결(확인 후).
- [ ] **Step 5 (사람):** 구르기 도중·콤보 도중에 전환시켜 끝난 뒤 자세·무적·시간 속도가 정상인지, 벽이나 화로에 끼지 않는지, 재시작 후 Space로 건너뛰면 결과가 같은지. 플레이어 코드 쪽 문제가 있으면 고치지 말고 A에게 요청한다.

### Task 12: 붉은 달

**Files:** Create `UI/RedMoonSky.cs`

**Interfaces:** `KnightPhase.OnStepStarted(Emerge)`에서 3초 전환 시작. 스카이박스는 `M_SkyEmberDusk`의 복사본을 만들어 색을 바꾸고 `OnDestroy`에서 원본 복원·복사본 해제. 햇빛 색·세기, 안개 색, 달 오브젝트(발광 원판) 켜기. 목표 색은 모두 인스펙터 값.

- [ ] **Step 1:** 작성, 컴파일 에러 0. 달 오브젝트 추가·연결(확인 후).
- [ ] **Step 2 (사람):** 붉은 하늘에서 예고 범위가 잘 읽히는지(안 읽히면 2페이즈 예고 색을 조정), 재시작하면 원래 하늘인지. `git status`에 하늘 머티리얼 변경이 없어야 한다.

### Task 13: 검 물고 연속 베기

**Files:** Create `Knight/WolfBladeComboPattern.cs`

- [ ] **Step 1:** 부채꼴 140도 반경 6 (0.6초, 18) → 0.15초 → 부채꼴 (0.5초, 18) → 원 반경 6.5 (1.0초, 30). `AttackRange` 5, 빈틈 1.8. 컴파일 에러 0, 2페이즈 목록에 연결(확인 후).
- [ ] **Step 2 (사람):** 2타가 실제로 맞는지, 마지막 전방위 베기를 피할 수 있는지.

### Task 14: 그림자 덮치기

**Files:** Create `Knight/ShadowPouncePattern.cs`

- [ ] **Step 1:** 몸 렌더러·콜라이더를 끄고(그동안 맞지 않음) 원 반경 3.5가 1.2초 따라옴 → 멈추고 0.6초 채움 → 그 자리로 옮겨 솟으며 판정 28. `AttackRange` 40, 빈틈 1.8. `Cleanup`에서 반드시 렌더러·콜라이더 복원. 컴파일 에러 0, 연결(확인 후).
- [ ] **Step 2 (사람):** 원이 멈춘 뒤 피할 수 있는지, 가라앉은 동안 플레이어가 죽어도 몸이 다시 보이는지.

### Task 15: 그림자 분신 협공

**Files:** Create `Knight/ShadowCloneChargePattern.cs`; 분신 오브젝트 2개(확인 후, 풀링 대상, 콜라이더 없음)

- [ ] **Step 1:** 플레이어를 향하는 서로 120도 다른 방향의 띠 3개를 0.7초 간격으로 띄우고 각 1.2초 채움, 채움이 끝난 순서대로 돌진(30m, 28m/s, 데미지 20, 대상 기록은 돌진마다 초기화). 본체의 순번은 무작위. 시작 지점은 NavMesh 안으로 보정. `AttackRange` 40, 빈틈 2.0. 컴파일 에러 0.
- [ ] **Step 2 (사람):** 세 번을 차례로 읽고 피할 수 있는지, 중간에 끊겨도 분신·띠가 안 남는지.

### Task 16: 월식의 포효

**Files:** Create `Knight/EclipseHowlPattern.cs`; 검 낙하 프리팹(확인 후, 풀 8)

- [ ] **Step 1:** `IsAvailable`은 마지막 사용 후 25초. 중앙으로 도약 → 원 8개(반경 2.5, 하나는 플레이어 위치, 나머지는 플레이어 주위 3~14m) 1.2초 → 검 낙하 데미지 20 → 0.7초 → 링이 중앙에서 15m/s, 폭 1.5m로 65m까지 퍼짐, 데미지 25, 대상당 1회. `AttackRange` 80, 빈틈 3.5. 컴파일 에러 0, 연결(확인 후).
- [ ] **Step 2 (사람):** 구르기(무적 0.3초)로 링을 통과할 수 있는지, 벽에 밀린 직후에도 피할 곳이 있는지, 중간에 보스를 죽여도 검·링이 안 남는지.

### Task 17: 한 판 확인과 기록

**Files:** Modify `PROGRESS.md`

- [ ] **Step 1 (사람):** 처음부터 끝까지 클리어. 한 판 시간(목표 3~5분), 늑대 기절 빈도, HP 3000, 붉은 하늘의 가독성, 프레임.
- [ ] **Step 2:** 골렘 씬 재확인.
- [ ] **Step 3:** `PROGRESS.md`에 상태, 조정한 수치, A에게 요청할 것(밀려나는 동작, 필요 시 컷신 중 플레이어 상태 초기화)을 적는다.
