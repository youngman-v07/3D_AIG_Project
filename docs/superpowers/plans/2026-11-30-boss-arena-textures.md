# 보스·아레나 텍스처 구현 계획

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** UV가 없는 골렘과 콜로세움에 트라이플래너 셰이더로 바위·트래버틴·모래 텍스처를 입힌다.

**Architecture:** 텍스처 6장(색 3, 노멀 3)을 넣고, 트라이플래너 셰이더 하나(월드·오브젝트 공간 전환)로 머티리얼 6개를 만든다. 두 FBX의 내장 머티리얼을 임포트 설정에서 새 머티리얼로 연결한다. 씬 오브젝트는 건드리지 않는다.

**Tech Stack:** Unity 6.3 (6000.3.22f1), URP 17.3 (PC 렌더러 = Forward+), HLSL 셰이더, MCP for Unity

**Spec:** `docs/superpowers/specs/2026-11-30-boss-arena-textures-design.md`

## Global Constraints

- 파일 위치: 텍스처 `Assets/_Project/Art/Textures`, 셰이더 `Assets/_Project/Art/Shaders`, 머티리얼 `Assets/_Project/Art/Materials`
- 셰이더 속성 기본값은 스펙의 초기값. 매직 넘버 없이 머티리얼에서 조정
- 씬 오브젝트 생성·삭제·수정 없음. 바꾸는 것은 에셋과 FBX 임포트 설정뿐
- 한 태스크에 파일 1~2개 수정(텍스처·머티리얼처럼 같은 종류 묶음은 한 단위로 본다)
- 플레이 판정은 사용자 몫. AI는 스크린샷과 콘솔로만 확인하고 "자연스럽다"고 단정하지 않음
- 커밋은 사용자가 요청할 때만

### 스펙과 다르게 하는 것 (사용자 확인 필요)

스펙은 Shader Graph(`SG_TriplanarStone`)였지만, 이 세션의 도구로는 Shader Graph 파일을 만들 수 없다. 대신 **HLSL 텍스트 셰이더** `TriplanarStone.shader`(셰이더 이름 `BossRaid/TriplanarStone`)로 만든다. 속성과 동작은 스펙과 같다. 노드 화면에서 고칠 수는 없지만, 모든 값은 머티리얼 인스펙터에서 조정할 수 있다.

### 테스트에 대해

자동 테스트는 없다(스펙 범위 밖). 각 태스크의 확인은 (1) 콘솔 에러 0개, (2) `ShaderUtil.ShaderHasError` false, (3) 프리뷰 씬 렌더 이미지, (4) 사용자 플레이 확인이다.

## Review Focus

1. **골렘 조각에 스케일이 있으면 오브젝트 공간 무늬 크기가 조각마다 달라진다.** → 오브젝트 좌표에 오브젝트 스케일(행렬 열 길이)을 곱해 Tile Size가 미터 단위로 맞게 한다 (Task 2). 확인: 스케일 1과 2인 큐브를 나란히 렌더해 무늬 크기가 같은지.
2. **골렘이 움직일 때 무늬가 미끄러진다.** → 오브젝트 공간 모드 (Task 2). 확인: 같은 큐브를 45도 돌려 렌더했을 때 무늬가 큐브와 함께 돌아가는지.
3. **그림자를 드리우지도 받지도 못한다.** → ShadowCaster 패스와 그림자 키워드는 설치된 URP `Lit.shader`와 같게 한다 (Task 2). 확인: 렌더 이미지에서 큐브 그림자가 바닥에 생기고, 큐브에 다른 물체의 그림자가 지는지.
4. **모래 위 붉은 공격 범위가 안 보인다.** → Task 5 스크린샷에 예고 범위를 포함해 사용자 확인.
5. **피격 플래시·발광 표식이 깨진다.** → 발광은 URP Lit 복사본으로 유지 (Task 3), 플래시는 머티리얼을 통째로 바꾸므로 영향 없음. 확인: 사용자 플레이.

---

### Task 1: 텍스처 넣기

**Files:**
- Create: `Assets/_Project/Art/Textures/T_GolemRock_Albedo.png`, `T_GolemRock_Normal.png`, `T_Travertine_Albedo.png`, `T_Travertine_Normal.png`, `T_Sand_Albedo.png`, `T_Sand_Normal.png`

**Interfaces:**
- Produces: 위 6개 텍스처 경로

- [ ] **Step 1: `Tools/Textures/source/`에서 복사** (Unity가 읽지 않는 보관 위치. 원본은 그대로 둔다)
  - `GolemRock_painted.png` → `T_GolemRock_Albedo.png`, `GolemRock_graded.png` → `T_GolemRock_Normal.png`
  - `Travertine_graded.png` → `T_Travertine_Albedo.png`, `Travertine_original.png` → `T_Travertine_Normal.png`
  - `Sand_graded.png` → `T_Sand_Albedo.png`, `Sand_original.png` → `T_Sand_Normal.png`
- [ ] **Step 2: 임포트 설정** — 색 텍스처는 Default·sRGB. 노멀은 Normal map + Create from Grayscale(`convertToNormalmap = true`), `heightmapScale = 0.25`(시작값). 6장 모두 Wrap Mode Repeat, Mip Map 켬, Aniso Level 4
- [ ] **Step 3: 확인** — 임포터 값을 읽어 위와 같은지, 콘솔 에러 0개

---

### Task 2: 트라이플래너 셰이더

**Files:**
- Create: `Assets/_Project/Art/Shaders/TriplanarStone.shader`

**Interfaces:**
- Produces: 셰이더 `BossRaid/TriplanarStone`, 속성
  - `_AlbedoMap`(2D), `_NormalMap`(2D, bump), `_BaseColor`(Color)
  - `_TextureStrength`(Range 0~1, 기본 0.8), `_TileSize`(Float m, 기본 4)
  - `_BlendSharpness`(Range 1~16, 기본 4), `_NormalStrength`(Range 0~2, 기본 1)
  - `_MacroStrength`(Range 0~1, 기본 0.3), `_MacroScale`(Float m, 기본 25)
  - `_Smoothness`(Range 0~1, 기본 0.1)
  - `[Toggle(_SPACE_OBJECT)] _ObjectSpace`(기본 0 = 월드)

- [ ] **Step 1: 패스 구조 확인** — `Library/PackageCache/com.unity.render-pipelines.universal@*/Shaders/Lit.shader`를 읽고 ForwardLit, ShadowCaster, DepthOnly, DepthNormals 패스의 `#pragma multi_compile` 목록과 include를 적어 둔다. Forward+ 키워드 이름은 이 파일에 있는 것을 그대로 쓴다(추측 금지)
- [ ] **Step 2: 셰이더 작성**
  - ForwardLit: `UniversalFragmentPBR(InputData, SurfaceData)`로 조명
  - 색 = `lerp(_BaseColor, _BaseColor * 트라이플래너색, _TextureStrength)` × 매크로 얼룩
  - 노멀 = 트라이플래너 노멀(축마다 접선 공간 노멀을 해당 축 기준으로 변환해 섞음), 세기 = `_NormalStrength * _TextureStrength`
  - 투영 좌표: 월드 모드는 월드 위치 / `_TileSize`, 오브젝트 모드는 (오브젝트 위치 × 오브젝트 스케일) / `_TileSize`, 섞는 가중치는 오브젝트 법선 기준
  - 매크로 얼룩: 월드(또는 오브젝트) 위치 / `_MacroScale`로 `_AlbedoMap`을 한 번 더 샘플해 밝기만 쓰거나, 값 노이즈 함수로 구현(구현자 선택). 밝기 범위 `1 ± _MacroStrength * 0.5`
  - ShadowCaster, DepthOnly, DepthNormals: 같은 CBUFFER(`UnityPerMaterial`)를 쓰는 자체 패스. URP 헬퍼(`GetShadowPositionHClip` 등)는 Step 1에서 확인한 include를 따른다
- [ ] **Step 3: 컴파일 확인** — `ShaderUtil.ShaderHasError` false, `ShaderUtil.GetShaderMessages` 에러 0개, 콘솔 에러 0개
- [ ] **Step 4: 프리뷰 렌더 확인** (임시 머티리얼, 프리뷰 씬, 방향광 + 그림자)
  - 바닥 평면(월드 모드, 모래) 위에 큐브 3개(오브젝트 모드, 바위): 스케일 1, 스케일 2, 45도 회전
  - 기대: 큐브 그림자가 바닥에 생김 / 스케일 1·2 큐브의 무늬 크기가 같음 / 회전 큐브의 무늬가 큐브와 함께 돌아감 / 면 사이 섞이는 경계가 심하게 번지지 않음
  - 이미지를 사용자에게 보여 준다

---

### Task 3: 머티리얼 6개

**Files:**
- Create: `Assets/_Project/Art/Materials/M_GolemStone.mat`, `M_GolemStoneLight.mat`, `M_GolemStoneDark.mat`, `M_GolemGlow.mat`, `M_ArenaStone.mat`, `M_ArenaSand.mat`

**Interfaces:**
- Consumes: Task 1 텍스처, Task 2 셰이더 속성
- Produces: 위 6개 머티리얼 경로

- [ ] **Step 1: 지금 FBX 내장 머티리얼 값 읽기** — Golem.fbx의 4종과 Arena_Colosseo.fbx의 `Stone`·`Sand`의 `_BaseColor`, 골렘 발광의 `_EmissionColor`와 발광 키워드. 값을 기록해 둔다
- [ ] **Step 2: 생성**

| 머티리얼 | 셰이더 | 텍스처 | `_ObjectSpace` | `_TileSize` | `_TextureStrength` | `_BaseColor` |
| --- | --- | --- | --- | --- | --- | --- |
| M_GolemStone | TriplanarStone | GolemRock | 1 | 2.5 | 0.6 | Step 1 값 |
| M_GolemStoneLight | TriplanarStone | GolemRock | 1 | 2.5 | 0.6 | Step 1 값 |
| M_GolemStoneDark | TriplanarStone | GolemRock | 1 | 2.5 | 0.6 | Step 1 값 |
| M_GolemGlow | URP/Lit | 없음 | - | - | - | Step 1 값 + 발광 그대로 |
| M_ArenaStone | TriplanarStone | Travertine | 0 | 6 | 0.8 | Step 1 `Stone` 값 |
| M_ArenaSand | TriplanarStone | Sand | 0 | 4 | 0.75 | Step 1 `Sand` 값 |

- [ ] **Step 3: 확인** — 머티리얼 값 읽기, 콘솔 에러 0개

---

### Task 4: FBX 머티리얼 연결

**Files:**
- Modify: `Assets/_Project/Art/Models/Golem.fbx.meta`, `Assets/_Project/Art/Models/Arena_Colosseo.fbx.meta` (임포트 설정만)

**Interfaces:**
- Consumes: Task 3 머티리얼

- [ ] **Step 1: 내장 재질 이름 → 새 머티리얼로 remap** — `ModelImporter.AddRemap(new SourceAssetIdentifier(typeof(Material), 이름), 머티리얼)` 후 `SaveAndReimport()`
- [ ] **Step 2: 확인**
  - 두 FBX의 `GetExternalObjectMap()`에 6개(골렘 4, 아레나 2)가 들어 있는지
  - `Scene_BossTest`의 골렘 렌더러 61개와 아레나 렌더러가 새 머티리얼을 쓰는지(씬은 저장하지 않고 읽기만)
  - 아레나 콜라이더 오브젝트(`Arena_Collider`)의 렌더러는 꺼진 그대로인지
  - 콘솔 에러 0개

---

### Task 5: 게임 화면 확인과 값 맞추기

**Files:**
- Modify: Task 3 머티리얼 값만(필요 시), Task 1 노멀 `heightmapScale`(필요 시)

- [ ] **Step 1: 스크린샷 3장** (`Scene_BossTest`, 씬 저장 없이 Scene View 또는 임시 카메라): 아레나 전체, 플레이어 시점의 바닥과 벽, 골렘 가까이. 바닥 공격 범위가 보이는 장면도 하나(예고 오브젝트를 잠깐 켜고 찍은 뒤 원래대로)
- [ ] **Step 2: 사용자에게 보여 주고 값 조정** — Tile Size, Texture Strength, Normal Strength, Macro, Bumpiness. 바꾼 값은 기록
- [ ] **Step 3: 플레이 확인 요청 (사용자)** — 골렘 무늬 미끄러짐, 모래 위 공격 범위, 피격 플래시, 발광 표식

---

### Task 6: 기록

**Files:**
- Modify: `PROGRESS.md`

- [ ] **Step 1: 텍스처 섹션 추가** — 사용한 이미지와 손보기, 셰이더 속성과 최종값, HLSL로 바꾼 이유, Midjourney 이미지 사용 조건은 사용자가 확인한다는 점
- [ ] **Step 2: 커밋은 사용자가 요청하면**
