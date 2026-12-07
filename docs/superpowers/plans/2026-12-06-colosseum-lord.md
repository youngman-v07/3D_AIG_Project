# 콜로세움의 주인 구현 계획

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 전용 테스트 씬에서 입장 컷신 → 검투사 3라운드 → 황제 직접 전투 → 발악 → 사망 컷신까지 처음부터 끝까지 클리어할 수 있는 최종 보스전을 임시 모델로 만든다.

**Architecture:** 황제 본체 하나(`Health`, `BossController`)를 `EmperorPhase`가 3단계(투기 → 황제 → 발악)로 진행시키며 패턴 목록을 바꾼다. 1페이즈는 `Health`가 무적이고 `RoundDirector`가 검투사(`MinionController`)를 철창 게이트에서 내보낸다. 예고·판정·겹침 방지는 기존 `GroundTelegraph` / `HitArea` / `TelegraphGate` / `GatedPattern`을 그대로 쓰고, 구역 판정 패턴(발코니 심판·3페이즈 심판)은 새 `SectorJudgment`를 공유한다. 컷신 순서는 Boss가, 카메라·입력 차단·조명·소리는 UI가 이벤트를 구독해 맡는다.

**Tech Stack:** Unity 6.3 LTS(6000.3.x), URP, Input System, NavMesh, Unity MCP(컴파일·씬 작업), Blender 4.5 스크립트(맵).

**Spec:** `docs/superpowers/specs/2026-12-06-colosseum-lord-design.md`

**범위 밖:** 황제 모델·모션 제작(설계의 모델링 결정 표 기준, 단계별 렌더 비교가 필요해 이 계획 이후 별도 진행). 이 계획은 임시 모델(캡슐·박스)로 끝낸다. 검투사 외형 다듬기, 사운드 에셋 제작.

## Global Constraints
- 네임스페이스 `BossRaid.Boss` / `BossRaid.UI`. private 필드 `_camelCase` + `[SerializeField]`, public 필드 금지.
- 매직 넘버 금지: 설계의 수치는 모두 `[SerializeField]` 초기값.
- `Update`에서 `GetComponent`/`Find`/문자열 연결 금지. 지연 처리는 코루틴(`async` 금지). 이벤트 구독은 `OnDisable`에서 해제. 주석은 "왜"만. 풀링 대상(기둥·돌벽·창·낙뢰)은 미리 만들어 재사용하고 코드에 "풀링" 표시.
- `IDamageable`, `Health`, `GameManager`, `Scripts/Player/` 는 수정하지 않는다. 골렘·기사 씬의 동작은 그대로여야 한다.
- 새 황제 스크립트는 `Assets/_Project/Scripts/Boss/Emperor/`, 연출·UI는 `Assets/_Project/Scripts/UI/`.
- 보스·검투사 몸은 `Boss` 레이어. 공격은 `_targetMask`(Player 레이어), 한 번의 타격은 대상당 1회(`HitArea`의 `alreadyHit`).
- 예고: 흐린 범위 alpha 0.2 + 0에서 차오르는 채움 alpha 0.6, 바닥 0.02m(채움은 +0.01m).
- 플레이어 피격 무적 0.6초: 같은 패턴의 연속 타격 간격은 0.65초 이상.
- 한 번에 파일 1~2개 수정 → MCP `read_console`로 컴파일 에러 0 확인 후 다음. 한 번에 파일 5개 이상 생성하지 않는다.
- 씬 생성, 오브젝트 추가·삭제, 프리팹 생성, ProjectSettings 변경은 하기 전에 사용자에게 묻는다. 카메라 관련 연출은 개발자 A와 협의한 범위만(`Scripts/Player/` 수정 금지).
- `Debug.Log`는 남기지 않는다. 커밋·푸시는 사용자가 요청할 때만. 작업 브랜치 `feature/boss`.
- 테스트: 스크립트가 `Assembly-CSharp`에 있어 자동 테스트가 없다. 각 Task의 검증은 (1) 컴파일 에러 0, (2) MCP `execute_code`로 값·연결 확인, (3) 사람의 플레이 체크리스트. "동작한다"고 단정하지 않는다.

## Review Focus
- 컷신·무적 구간 중 플레이어 사망·재시작: 무적, 느린 시간, 입력 차단이 남지 않고 하늘·조명이 원래대로 돌아와야 한다(Task 10).
- 라운드 도중 플레이어 사망 또는 검투사 일부가 구석에 끼어 안 죽는 경우: 남은 검투사·불바닥·기둥 위험 구역이 치워지고, 라운드가 영원히 끝나지 않으면 안 된다(Task 3, 4).
- 플레이어가 황제석 낙하 지점·중앙에 서 있을 때 황제 등장: 데미지 없이 4m 이상 떨어진 자리에 나타나야 한다(Task 8).
- 한 번에 큰 피해로 HP 75%/45%/10% 경계를 여러 개 건너뜀: 발코니 심판과 3페이즈 진입이 각각 정확히 한 번, 순서대로 일어나야 한다(Task 7, 9).
- 안전 구역이 플레이어를 포함한 상태에서 예고 중 구역 밖으로 못 나가는 지형(벽 근처): 판정이 공정해야 한다(안전 구역 위치가 아레나 경계 안쪽, Task 6).

## 파일 구성

| 파일 | 책임 |
|---|---|
| `Tools/Blender/colosseo_detail.py` (수정), `Tools/Blender/build_emperor_box.py` | 황제석 맵 |
| `Boss/Emperor/EmperorPhase.cs` | 3페이즈 진행, 무적, 패턴 목록 교체, 이벤트 |
| `Boss/Emperor/RoundDirector.cs` | 철창 게이트에서 검투사 라운드 진행 |
| `Boss/Emperor/GladiatorShield.cs`, `GladiatorSpear.cs`, `GladiatorNet.cs`, `GladiatorTrident.cs` | 검투사 종류별 공격 |
| `Boss/Emperor/BrazierFloor.cs`, `PillarDropZone.cs` | 라운드 환경 위험 |
| `Boss/Emperor/SummonPool.cs` | 기둥·돌벽·창·낙뢰 풀 |
| `Boss/Emperor/SwordTriplePattern.cs`, `PillarSlamPattern.cs`, `StoneWallPattern.cs`, `SpearRowsPattern.cs`, `LightningPattern.cs` | 2페이즈 패턴 ①~⑤ |
| `Boss/Emperor/SectorJudgment.cs` | N구역 예고 + 안전 구역 + 낙뢰·창 판정 |
| `Boss/Emperor/BalconyJudgmentPattern.cs` | 발코니 심판과 지친 등장·그로기 |
| `Boss/Emperor/DesperationPattern.cs` | 3페이즈 심판 순환 |
| `UI/EmperorCutscene.cs`, `UI/CrowdAmbience.cs` | 컷신 4종, 관중 소리·횃불 조명 |
| `UI/RoundCounter.cs` | 1페이즈 라운드 표시, HP 바 전환 |

---

### Task 1: 황제석 맵 (Blender → Unity)

**Files:** Modify `Tools/Blender/colosseo_detail.py`; Create `Tools/Blender/build_emperor_box.py`; 참고 `.superpowers/colosseum_lord/emperor_box_A6.py`

**Interfaces (Produces):** 경기장 모델에 황제석 포함, 황제석 데크 위 오브젝트 `EmperorBoxSeat`(Transform, 앉는 위치)와 `EmperorBoxJump`(낙하 시작점), 아레나 중앙 기준 θ=0(+X 끝, 유니티에서 180° 회전 반영).

- [ ] **Step 1: `seat_layer`에 `REMOVED={0, AISLES-1}` 처리 추가** — ±9° 통로 두 개를 제거하고 해당 구간 좌석 블록을 합친다(A6 스크립트의 패치 로직 그대로). 검증: 블렌더 상단 정사영 렌더에서 황제석 뒤 좌석이 끊기지 않는다.
- [ ] **Step 2: `build_emperor_box.py`로 A6의 황제석을 정식 스크립트로 옮긴다** — 두 모서리 이음새를 고친다. 검증: 상단 렌더가 장축 기준 좌우 대칭, 삼각형 ≈ 8,200.
- [ ] **Step 3: 경기장 재빌드 후 유니티 임포트** — 사용자 확인 후 `Art` 아래 기존 경기장 모델 교체. 검증: 콘솔 에러 0, 골렘·기사 씬에서 황제석이 보이고 기존 동선이 유지된다.
- [ ] **Step 4: NavMesh 재베이크** (사용자 확인 후). 검증: 아레나 바닥 이동 가능, 황제석 위는 NavMesh 없음.
- [ ] **Step 5: 플레이 체크** — 객석 시야·성능(프레임) 저하 없음. 사람이 판정.

### Task 2: 풀과 구역 판정 공용 부품

**Files:** Create `Boss/Emperor/SummonPool.cs`, `Boss/Emperor/SectorJudgment.cs`

**Interfaces (Produces):**
- `SummonPool`: `public GameObject Rent(Vector3 position, Quaternion rotation);` `public void Return(GameObject instance);` `public void ReturnAll();` — 인스펙터에 `_prefab`, `_initialCount`; 풀이 부족하면 하나 더 만든다.
- `SectorJudgment`: `public IEnumerator Run(int sectorCount, int safeCount, float telegraphTime, int damage, Transform center, float radius, bool spears, bool lightning, Transform[] avoidPoints = null);` `public void Cancel();` — 구역을 부채꼴 `GroundTelegraph`로 보여 주고 `safeCount`개를 안전 구역으로 비운다. 안전 구역은 플레이어 위치와 아레나 경계 안쪽 구역에서만 고른다. 예고 후 위험 구역에 `HitArea.Sector`로 판정하고 낙뢰·창을 `SummonPool`에서 빌려 연출한다.

- [ ] **Step 1: `SummonPool` 작성** — 검증(MCP `execute_code`): 풀에서 `Rent` 5회 후 `ReturnAll`하면 활성 인스턴스 0.
- [ ] **Step 2: `SectorJudgment` 작성** — 4구역·안전 1, 8구역·안전 2 두 경우를 인스펙터 값으로 지원. 검증: 컴파일 에러 0, `Run(4, 1, 2.0f, 30, ...)`을 테스트 씬에서 실행하면 안전 구역은 항상 플레이어 위치가 있는 구역 또는 인접 구역 중 하나이고 아레나 밖을 가리키지 않는다.
- [ ] **Step 3: 중간 취소** — `Cancel()` 호출 시 예고·낙뢰·창이 모두 사라진다. 검증: 실행 중 `Cancel()` 후 활성 예고 0.

### Task 3: 라운드 진행기와 1라운드 (검투사 3)

**Files:** Create `Boss/Emperor/RoundDirector.cs`; Modify `Scripts/Boss/MinionController.cs` (필요 시 읽기 전용 확장만, 기존 시그니처 유지)

**Interfaces (Produces):**
- `RoundDirector`: `public event Action<int, int> OnRoundStarted;` (현재, 전체) `public event Action OnAllRoundsCleared;` `public void Begin();` `public void Abort();` — 라운드 데이터는 `[SerializeField] RoundData[]`(검투사 프리팹 + 수 + 출현 게이트 + 환경 플래그). 모든 검투사가 `OnDied`면 다음 라운드, 마지막이면 `OnAllRoundsCleared`. 라운드당 제한 시간(초기 60초) 초과 시 남은 검투사를 강제 정리하고 다음으로.
- 기존 `MinionController.Init(Transform target, GameManager gameManager)`로 대상 주입.

- [ ] **Step 1: 데이터 구조와 `Begin`/`Abort` 작성** — 두 철창 게이트에서 번갈아 출현(게이트 열림 애니메이션 `StageGates` 방식 재사용; 필요한 공개 메서드가 없으면 사용자에게 묻기).
- [ ] **Step 2: 1라운드 구성** — 기존 `ChargePattern` 기반 근접 검투사 3(돌진 + 베기, 예고 0.8초). 검증: 컴파일 에러 0, `Begin()` 후 3명 출현, 모두 처치 시 `OnRoundStarted(2, 3)`.
- [ ] **Step 3: `Abort()`와 플레이어 사망 처리** — `GameManager.OnGameEnded` 구독(`OnDisable` 해제)으로 남은 검투사 파괴. 검증: 라운드 중 `Abort()` 후 씬에 검투사 0.
- [ ] **Step 4: 플레이 체크리스트** — 1라운드가 약 30초에 끝나는지.

### Task 4: 2·3라운드 (검투사 종류와 환경 위험)

**Files:** Create `Boss/Emperor/GladiatorShield.cs`, `GladiatorSpear.cs`, `GladiatorNet.cs`, `GladiatorTrident.cs` (Task 4a: 방패·창, 4b: 그물·삼지창), `Boss/Emperor/BrazierFloor.cs`, `PillarDropZone.cs`

**Interfaces (Consumes):** `RoundDirector.RoundData`(Task 3), `SummonPool`(Task 2), `MinionAttack` 기반 클래스. **(Produces):** `BrazierFloor.Activate()/Deactivate()`, `PillarDropZone.Begin(Transform target)/End()`.

- [ ] **Step 1: 방패병** — 정면 부채꼴 방어(정면 피격 데미지 무효·후방은 정상). 검증: 컴파일 에러 0, `execute_code`로 정면/후방에서 `TakeDamage` 호출 결과 비교.
- [ ] **Step 2: 창병** — 직선 찌르기(폭·길이 인스펙터, 예고 `ShowStrip`). 검증: 예고 후에만 판정.
- [ ] **Step 3: 화로 불바닥** — 지정 화로 주변 원형 지속 피해 지대(틱 간격 0.65초 이상). `RoundDirector`가 2·3라운드에서 켜고 종료 시 끈다.
- [ ] **Step 4: 그물병** — 느린 원형 투척, 맞으면 이동 감속(시간 인스펙터). 삼지창병 — 짧은 3연 찌르기.
- [ ] **Step 5: 기둥 낙하 구역** — 무작위 원형 예고 후 기둥이 떨어져 피해(`SummonPool`). 검증: 라운드 종료 시 예고·기둥 모두 사라진다.
- [ ] **Step 6: 2·3라운드 구성 연결** — 2라운드 방패 2+창 2+화로, 3라운드 그물 1+삼지창 2+화로+기둥. 플레이 체크: 총 1.5분 안팎, 라운드가 부담 없이 읽히는지.

### Task 5: 황제 본체와 `EmperorPhase` 골격

**Files:** Create `Boss/Emperor/EmperorPhase.cs`; Modify `Scripts/Boss/BossController.cs`는 기존 `SetPatterns`/`SetPatternInterval`/`Hold`/`Resume`/`RunStationary`만 사용(수정 없음 목표)

**Interfaces (Produces):**
- `public enum EmperorStage { Rounds, Emperor, Desperation }`
- `EmperorPhase`: `public EmperorStage Stage { get; }` `public event Action<EmperorStage> OnStageChanged;` `public event Action<int> OnBalconyJudgment;` (몇 번째) `public void RequestSkip();`
- 전환 규칙: 1→2는 `RoundDirector.OnAllRoundsCleared`, 2→3은 `Health.Current <= Max * _desperationRatio`(초기 0.10, 인스펙터에서 0.05~0.10), 발코니 심판은 HP 75%·45% 각 1회. 한 번에 여러 경계를 넘으면 순서대로 한 번씩만(큰 타격 시 우선순위: 가장 높은 미발동 경계만 먼저, 끝난 뒤 다음 경계 확인).

- [ ] **Step 1: 상태와 이벤트, 1페이즈 무적(`SetInvincible(true)`) 설정.** 검증: 시작 시 `Stage == Rounds`, 데미지 호출 시 HP 변화 없음.
- [ ] **Step 2: 1→2 전환 훅** — 컷신 이벤트 호출 지점만 만들고(Task 10에서 채움) 무적 해제, `SetPatterns(phaseTwoPatterns)`, `SetPatternInterval(2.5f)`(`_patternInterval` 인스펙터).
- [ ] **Step 3: 경계 판정** — `Health.OnDamaged` 구독 후 `OnDisable`에서 해제. 검증(`execute_code`): HP 80%에서 70% 이하로 한 번에 떨어뜨리면 `OnBalconyJudgment(1)` 1회, 40%로 한 번에 떨어뜨리면 이어서 `(2)` 1회.
- [ ] **Step 2에서 연결한 3페이즈 진입도 같은 방식으로 확인** — 5% HP 근처로 한 번에 떨어지면 `Stage == Desperation`이 한 번만.

### Task 6: 2페이즈 패턴 ① 대검 3연속, ② 기둥 내려찍기

**Files:** Create `Boss/Emperor/SwordTriplePattern.cs`, `Boss/Emperor/PillarSlamPattern.cs`

**Interfaces (Consumes):** `GatedPattern`, `GroundTelegraph`, `HitArea`, `TelegraphGate`, 기존 `CrescentWave`(검기), `SummonPool`. **(Produces):** 두 패턴 모두 `BossPattern`을 상속하며 `RecoverTime`(후딜)이 인스펙터 값(① 1.8초, ② 2.0초).

- [ ] **Step 1: ① 대검 3연속** — 가로(`ShowSector` 반경 5m 120°, 예고 0.8초, 20), 세로(`ShowStrip` 폭 2×6m, 0.7초, 20), 검기(폭 3m·최대 25m 직선, 1.2초, 35)를 순서대로. 검증: 컴파일 에러 0, 예고 순서와 대상당 1회 피해(`alreadyHit`)를 `execute_code`로 확인. `MinRange`는 설계의 근거리 선호(5~12m)에 맞춰 인스펙터에서.
- [ ] **Step 2: ② 기둥 내려찍기** — 플레이어 위치 원형 예고 1.5초 → 기둥이 위에서 떨어짐(`SummonPool`) → 반경 4m, 35 → 약 3초 후 반환. 검증: 기둥이 3초 후 풀로 돌아가고, 보스가 중간에 죽으면(`Cancel`) 즉시 사라진다.
- [ ] **Step 3: 오만 연출 훅** — 후딜 중 조롱 모션 호출 지점(빈 이벤트 `OnTaunt`)만 둔다. 모션은 범위 밖.
- [ ] **Step 4: 플레이 체크리스트** — ①의 검기가 회피 가능한지, ②가 이동 중 플레이어를 억지로 맞추지 않는지.

### Task 7: 2페이즈 패턴 ③ 돌벽, ④ 창 열, ⑤ 낙뢰 + 패턴 선택

**Files:** Create `Boss/Emperor/StoneWallPattern.cs`, `Boss/Emperor/SpearRowsPattern.cs`, `Boss/Emperor/LightningPattern.cs`

- [ ] **Step 1: ③ 돌벽** — 벽 2개 사이 3m 틈, 10×18m 띠, 예고 1.0초, 30 + 넉백(플레이어 `CharacterController` 이동은 `Scripts/Player/` 수정 없이 `IDamageable` 피해 + 별도 밀기 컴포넌트가 필요하면 사용자에게 묻기), 후딜 1.5초. 검증: 틈 위치에 서 있으면 피해 0.
- [ ] **Step 2: ④ 창 열** — 폭 3×20m, 차오름 1.0초, 창이 0.2초 간격으로 솟음, 20, 후딜 1.2초. 검증: 창은 `SummonPool`로 빌리고 끝나면 반환.
- [ ] **Step 3: ⑤ 낙뢰 ×3** — 원형 반경 2.5m, 예고 1.0초, 0.6초 간격, 20 ×3, 후딜 1.5초. 왕홀 모션 훅은 빈 이벤트로 남김.
- [ ] **Step 4: 패턴 선택 규칙 연결** — 간격 2.5초, 같은 패턴 연속 금지, ①②③은 5~12m 근거리 선호, ④⑤는 7m 이상 선호(기존 `BossController`의 `MinRange`/`AttackRange`/`IsAvailable` 활용; 변경이 필요하면 사용자에게 묻기). 검증: `execute_code`로 20회 선택 시 같은 패턴 연속 0회.
- [ ] **Step 5: 플레이 체크리스트** — 2페이즈 단독 1분 플레이로 ①~⑤가 모두 나오고 읽히는지.

### Task 8: 발코니 심판과 지친 등장

**Files:** Create `Boss/Emperor/BalconyJudgmentPattern.cs`

**Interfaces (Consumes):** `SectorJudgment.Run(...)`(Task 2), `EmperorPhase.OnBalconyJudgment`(Task 5), `EmperorBoxJump`/`EmperorBoxSeat`(Task 1). **(Produces):** `public IEnumerator Perform(Transform target);` — `EmperorPhase`가 HP 75%·45%에서 한 번씩 호출한다. 호출 중 황제는 무적, 끝나면 무적 해제.

- [ ] **Step 1: 사라짐과 황제석 이동** — 황금빛 연출 훅 후 본체를 황제석으로 옮기고 `Hold()`.
- [ ] **Step 2: 4구역 심판** — `SectorJudgment.Run(4, 1, 2.0f, 30, ..., spears: true, lightning: true)`. 검증: 안전 구역이 항상 1개, 예고 2.0초.
- [ ] **Step 3: 지친 등장** — 경고 0.5초 후 경기장 중앙 부근에 등장. 플레이어가 중앙 4m 이내면 플레이어로부터 4m 이상 떨어진 가장 가까운 빈 자리(아레나 경계 안쪽). 등장 시 데미지 없음. 검증: 플레이어를 중앙·벽 근처·황제석 아래에 두고 각각 등장 위치가 4m 이상 떨어져 있다.
- [ ] **Step 4: 그로기** — 약 6초(`_groggyTime` 인스펙터), 이동·공격 없음, 피격 가능. 끝나면 `Resume()`. 검증: 그로기 중 `Health`가 데미지를 받고, 종료 후 패턴이 재개된다.
- [ ] **Step 5: 중단** — 플레이어 사망·보스 사망 시 `SectorJudgment.Cancel()` 후 상태 복귀. 검증: 도중 `Abort` 후 예고 0·무적 해제.

### Task 9: 3페이즈 발악 심판

**Files:** Create `Boss/Emperor/DesperationPattern.cs`; Modify `Boss/Emperor/EmperorPhase.cs`

**Interfaces (Consumes):** `SectorJudgment.Run`, 2페이즈 패턴 ①~⑤. **(Produces):** `DesperationPattern`: `public IEnumerator Cycle(Transform target);`

- [ ] **Step 1: 시그니처 심판** — 포효(훅), `SectorJudgment.Run(8, 2, 2.0f, 40, ...)`를 3연속, 연속마다 안전 구역이 바뀐다. 검증: 3회 연속 안전 구역이 서로 다르다.
- [ ] **Step 2: 순환** — 심판 3회 → 탈진 빈틈 3.5초(Task 8의 지친 등장 재사용) → P2 패턴 1~2개 연계 → 반복.
- [ ] **Step 3: 속도 보정** — 모션 ×1.25(`_motionSpeedScale`), 패턴 간격 1.0초. 예고 시간은 P2 값의 `_minTelegraphRatio`(초기 0.7) 아래로 내려가지 않음. 검증: 모든 예고 시간 ≥ P2 값 × 0.7을 `execute_code`로 확인.
- [ ] **Step 4: 플레이 체크리스트** — 심판의 안전 구역이 한눈에 보이는지, 3연속이 과하지 않은지(사람 판정).

### Task 10: 컷신 4종과 관중·조명

**Files:** Create `UI/EmperorCutscene.cs`, `UI/CrowdAmbience.cs`; Modify `Boss/Emperor/EmperorPhase.cs`

**Interfaces (Consumes):** `EmperorPhase.OnStageChanged`와 컷신 시작·끝 이벤트(`Action<bool> OnCutsceneStarted`, `OnCutsceneFinished`, `RequestSkip()`; 기존 `KnightPhase`와 같은 시그니처 형식), `PlayerInputLock`, `ScreenFade`. **(Produces):** `CrowdAmbience`: `public void Cheer();` `public void Murmur();` `public void Silence();` `public void SetTorches(bool lit, bool oneByOne);`

- [ ] **Step 1: 입장 컷신(약 5초)** — 팡파르·환호·황제가 황제석에 걸어와 앉음. 재도전(`_seen`) 시 스킵 가능. 검증: 스킵 후 상태(위치·무적·입력 차단 해제)가 스킵 없이 본 경우와 같다.
- [ ] **Step 2: 1→2 전환(약 6초)** — 박수, 도약, 착지 충격파(데미지 없음), 검 뽑음. 무적, 스킵 가능. 검증: 종료 후 무적 해제, 시간 배율 1.
- [ ] **Step 3: 2→3 전환(약 3초)** — 왕관 움켜쥠, 포효, 환호 끊김, 횃불 하나씩 꺼짐, 금빛 균열이 구역 표시. 재도전 시 스킵.
- [ ] **Step 4: 사망 컷신(약 6초)** — 무릎, 왕관 굴러감, 침묵, 금빛 가루, 횃불 재점등, 게이트 열림, 결과 화면. 플레이어 환호·새 주인 연출은 만들지 않는다. 검증: 사망 컷신 후 결과 화면이 뜨고 조명·소리가 원래대로.
- [ ] **Step 5: 구르기·콤보 중 컷신 시작** — 기사 컷신과 같이 구르기가 끝나길 기다린 뒤 입력 차단. 검증: 컷신 종료 후 플레이어가 무적·기울어진 자세에 갇히지 않는다.
- [ ] **Step 6: 관중 소리·조명 연결** — ②⑤·심판에서 `Cheer`, 빈틈 타격 시 `Murmur`, 그로기 중 `Silence`. 소리 에셋이 없으면 자리만 연결(범위 밖).

### Task 11: UI — 라운드 표시와 HP 바 전환

**Files:** Create `UI/RoundCounter.cs`; Modify `UI/BossHealthBar.cs` (읽기 전용 확장만, 시그니처 유지)

**Interfaces (Consumes):** `RoundDirector.OnRoundStarted(int current, int total)`, `EmperorPhase.OnStageChanged`.

- [ ] **Step 1: `RoundCounter`** — 1페이즈 동안 "1/3" 표시, 2페이즈 시작 시 숨김. 이벤트 구독·`OnDisable` 해제. 폴링 금지.
- [ ] **Step 2: HP 바 전환** — 1페이즈 숨김, 2페이즈 시작 컷신 끝에 전체 HP로 등장. 검증: 1페이즈 중 바 비표시, 전환 후 가득 찬 채 표시.
- [ ] **Step 3: 플레이 체크** — 한글 폰트 표시, 해상도별 위치.

### Task 12: 스테이지 연결과 통합 테스트 씬

**Files:** Modify `Assets/_Project/.../StageCatalog.asset` (스테이지 3 등록), Create `Scenes/Scene_EmperorTest`(사용자 확인 후), 필요 시 프리팹 `Prefabs/Emperor.prefab`

- [ ] **Step 1: 사용자에게 씬·프리팹 생성 허락을 구한다.** 승인 후 임시 모델(캡슐·박스)로 황제·검투사 프리팹 생성, 황제석 위치 마커 배치.
- [ ] **Step 2: 컴포넌트 연결** — `Health`, `BossController`, `EmperorPhase`, `RoundDirector`, 패턴 5종, `SectorJudgment`, `SummonPool` 연결. MCP `execute_code`로 필수 참조가 비어 있지 않은지 확인.
- [ ] **Step 3: 스테이지 카탈로그 등록** — 스테이지 흐름(로비 → 게이트 → 암전 → 전투 → 게이트 열림 → 출구 → 해금)에 통합. 골렘·기사 스테이지가 그대로 동작하는지 확인.
- [ ] **Step 4: 전체 플레이 체크리스트(사람이 판정)** — 입장 컷신 → 1페이즈 3라운드 → 전환 → 2페이즈 ①~⑤ → 발코니 심판 2회 → 3페이즈 → 사망 컷신 → 결과 화면까지 한 판이 3~5분인지, 플레이어 사망·재시작 시 잔여물이 없는지.

---

## 자체 점검 메모
- 설계 대조: 맵(T1), 1페이즈(T3·4), 2페이즈 ①~⑤(T6·7), 발코니 심판(T8), 3페이즈(T9), 컷신·관중(T10), UI(T11), 통합(T12), 모델링은 범위 밖으로 명시.
- 타입 일관성: `SectorJudgment.Run`, `SummonPool.Rent/Return/ReturnAll`, `EmperorPhase` 이벤트 이름이 Task 간 같은 이름으로 쓰였다.
- 확인 필요: 돌벽 넉백이 플레이어 코드 수정 없이 가능한지(T7), 철창 게이트 열림 API 노출 여부(T3). 둘 다 구현 전에 사용자에게 묻는다.
