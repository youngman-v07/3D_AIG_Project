# 골렘 바위·수정 외형 교체 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 보스 골렘 모델 `Golem.fbx`를 D안(V4c 바위 표면 + 수정 다발)으로 덮어써서, 코드 수정 없이 게임 속 보스 외형을 바꾼다.

**Architecture:** 이미 만든 Blender 시안 `Golem_V4c_XD`를 원래 골렘의 이름·계층·머티리얼 슬롯 규칙에 맞게 정리하는 Blender 스크립트 하나를 만들고, 그 스크립트가 검사 후 `Golem.fbx`로 내보낸다. Unity 쪽은 같은 GUID 파일이 바뀌는 것뿐이라 씬·코드는 건드리지 않는다.

**Tech Stack:** Blender 4.5 Python(bpy) — Unity MCP `blender_bridge` run_python으로 실행, Unity 6.3 URP, MCP for Unity.

**Spec:** `docs/superpowers/specs/2026-12-01-golem-rock-crust-swap-design.md`

## Global Constraints
- 관절 15개 이름·계층 유지: `Model`, `TorsoPivot`, `BreathPivot`, `ArmPivot_*`, `ElbowPivot_*`, `WristPivot_*`, `HipPivot_*`, `KneePivot_*`, `HockPivot_*` (`*` = `_L`, `_R`).
- 코드가 찾는 조각 이름 유지: `Shoulder_*`, `ArmSlab1~5_*`, `Rune1~5_*` (`Rune2`·`Rune4` = 수정 메쉬, `Rune1·3·5·6` = 같은 이름·부모·위치의 빈 오브젝트).
- 머티리얼 슬롯 이름: `M_GolemStone`, `M_GolemStoneLight`, `M_GolemStoneDark`, `M_GolemGlow`, `M_GolemCrystal` (`.001` 같은 접미사 금지).
- 골렘 전체 30,000 삼각형 이하.
- 쉬는 자세에서 발바닥·주먹 바닥 높이 0(허용 ±0.05m). 바닥 올림 0.53m는 최상위 `Golem`이 아니라 `Model`에 넣는다.
- FBX 설정: `apply_scale_options="FBX_SCALE_ALL"`, `mesh_smooth_type="FACE"`, `use_mesh_modifiers=True`, `object_types={"EMPTY","MESH"}`.
- `Assets/` 밖 수정은 `Tools/Blender/`의 새 스크립트만. ProjectSettings·Packages 금지. `Golem.fbx.meta`는 건드리지 않는다.
- 씬(`Scene_BossTest`)은 수정·저장하지 않는다. 커밋은 사용자가 요청할 때만.

## Review Focus
- `BossArmSegments`가 `Rune1·3·5`를 빈 오브젝트로 받았을 때 null 참조 없이 흔들림이 동작해야 한다 → Task 2 Step 3의 플레이 모드 콘솔 확인.
- 씬의 보스 인스턴스가 덮어쓴 FBX에서 `HeldRock`(손목 아래 씬 쪽 자식)을 잃지 않아야 한다 → Task 2 Step 2.
- `M_GolemCrystal`이 Unity에서 기본(분홍/회색) 재질로 빠지지 않아야 한다 → Task 2 Step 2.
- C 거인형 다리 길이 때문에 걷기에서 발이 바닥을 파고들거나 뜨면 안 된다 → Task 3 사람 확인(수치 조정은 별도 작업).
- 원본으로 되돌릴 수 있어야 한다 → Task 2 Step 1에서 `git show 20adb09:...`로 되돌리는 명령을 보고서에 남긴다.

---

### Task 1: 정리·검사·내보내기 스크립트

**Files:**
- Create: `Tools/Blender/build_golem_crust.py`
- 입력(읽기만): `.superpowers/golem3d/crust/golem_V4c_crystal_D.blend` (오브젝트 `Golem_V4c_XD`)

**Interfaces:**
- Produces: `prepare(root) -> bpy.types.Object` (원래 이름으로 정리된 새 루트 `Golem`), `validate(root) -> list[str]` (실패 메시지 목록, 비면 통과), `export(root, fbx_path: str) -> None`. 스크립트 실행 시 `blend → prepare → validate → (통과 시) export`, 보고서를 stdout에 출력.

- [ ] **Step 1: `validate(root)` 작성 (검사 먼저)**

검사 항목과 실패 메시지:
- 관절 15개 + `Shoulder_L/R` + `ArmSlab1~5_L/R` + `Rune1~5_L/R` 이름이 루트 아래 정확히 존재 (접미사 없음) → `"missing: <name>"`
- `Rune2_*`, `Rune4_*`는 MESH, `Rune1/3/5/6_*`는 EMPTY → `"rune type: <name>"`
- 모든 메쉬 머티리얼 이름 ∈ 5개 목록 → `"material: <obj>:<mat>"`
- 삼각형 합 ≤ 30000 → `"tris: <n>"`
- 바닥 높이: 바위 조각은 상자 밑면 아래로 조금 내려오므로, `Foot_*`·`HandBack_*`·`FingerBlock_*` 메쉬의 월드 최저 z가 -0.30 ≤ z ≤ 0.05 범위 → `"floor: <name> <z>"` (시험 FBX에서 0.53 올림이 빠졌을 때 -0.74였으므로 이 범위가 올림 누락을 잡는다)
- 루트 `Golem` 위치 (0,0,0) → `"root offset"`

- [ ] **Step 2: 현재 `Golem_V4c_XD`에 `validate`만 돌려 실패 확인**

Run: blender_bridge run_python로 스크립트를 `validate`만 실행하는 모드로 호출.
Expected: `missing:` (접미사 `_V4c_XD` 때문), `rune type:`, `material: ...M_GolemCrystal` 이외 접미사, `root offset` 실패가 나온다.

- [ ] **Step 3: `prepare(root)` 구현**

순서: 사본을 만들고(원본 시안 보존) → 이름에서 `_V4c_XD` 등 접미사 제거, 충돌 나는 기존 `Golem` 계열 오브젝트는 이 씬(`Spike_Forearm`) 안에서만 임시 이름으로 비킨다 → `Crys_Rune2_*`·`Crys_Rune4_*`를 각 `Rune2/4_*` 자리로: 원래 `Rune` 메쉬는 지우고 수정 오브젝트를 그 이름으로 바꾸되 부모는 원래 룬의 부모 → 나머지 `Rune*`은 같은 부모·`matrix_world`의 EMPTY로 교체 → 나머지 `Crys_*`는 `Crystal_<부위>_<번호>`로 이름 변경 → 머티리얼을 정확한 이름의 5개 데이터블록으로 교체(`.001` 붙은 것은 정확한 이름 블록으로 바꿈) → 루트 `Golem` 위치 z 0.53을 `Model.location`에 더하고 루트는 (0,0,0).

- [ ] **Step 4: `validate` 다시 실행해 통과 확인**

Expected: 실패 목록 비어 있음, 보고서에 삼각형 수(약 27,000)와 발·주먹 바닥 높이 출력.

- [ ] **Step 5: `export(root, fbx_path)` 구현 후 임시 경로로 시험 내보내기**

경로: `.superpowers/golem3d/crust/Golem_D_check.fbx`. Global Constraints의 FBX 설정 그대로.
Expected: 파일 생성, 크기 > 0. 이 단계에서는 `Assets/`에 쓰지 않는다.

---

### Task 2: `Golem.fbx` 덮어쓰기와 Unity 확인

**Files:**
- Modify: `Assets/_Project/Art/Models/Golem.fbx` (덮어쓰기)
- Delete (사용자 확인 후): `Assets/_Project/Art/Models/Golem_V4c_Test.fbx`, `.meta`

**Interfaces:**
- Consumes: Task 1 스크립트 (`export(root, "D:/BossRaid_Arena/Assets/_Project/Art/Models/Golem.fbx")`)

- [ ] **Step 1: 덮어쓰기 실행**

Task 1 스크립트를 실제 경로로 실행. 보고서에 되돌리기 명령을 남긴다:
`git show 20adb09:Assets/_Project/Art/Models/Golem.fbx > Assets/_Project/Art/Models/Golem.fbx`

- [ ] **Step 2: Unity 임포트·편집 모드 확인**

Run: `refresh_unity(scope="assets", mode="force")` → `read_console(types=["error","warning"])`.
Expected: 에러 없음.
그다음 `execute_code`로 `Boss/Golem` 아래를 읽어 확인(씬 수정 없음):
- Global Constraints의 이름 전부 존재
- `WristPivot_R` 아래 `HeldRock` 존재
- 모든 Renderer의 sharedMaterials가 null 아니고 이름이 5개 목록 안 (`M_GolemCrystal` 포함)
- 씬 `isDirty == false`

- [ ] **Step 3: 플레이 모드 짧은 확인**

`manage_editor`로 플레이 시작 → 몇 초 뒤 `read_console(types=["error"])` → 플레이 종료.
Expected: `BossMotion`/`BossArmSegments` 관련 NullReference 없음. 정지 화면 스크린샷 1장(보스 정면).

- [ ] **Step 4: 시험 파일 정리**

사용자에게 `Golem_V4c_Test.fbx` 삭제를 확인받은 뒤 `.fbx`와 `.meta` 삭제 → refresh → 콘솔 에러 없음.

---

### Task 3: 사람 플레이 확인 (AI가 판정하지 않음)

- [ ] **Step 1: 사용자에게 확인 목록 전달**

걷기(발이 바닥을 파고들거나 미끄러지는지), 내려찍기·휘두르기·돌진, 팔 휘두를 때 석판과 수정이 함께 흔들리는지·수정이 석판을 파고드는지, 바위 던지기(`HeldRock` 위치). 어색한 항목은 `BossMotionData` 수치 조정 또는 수정 크기 조정의 별도 작업으로 적는다.
