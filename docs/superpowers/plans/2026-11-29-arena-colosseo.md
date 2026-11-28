# Arena_Colosseo 생성 계획

**Goal:** 설계서 수치대로 콜로세움 아레나 메쉬를 Blender 스크립트로 생성하고 FBX로 내보낸다.
**Spec:** `docs/superpowers/specs/2026-11-29-arena-colosseo-design.md`
**Tech:** Blender 4.5 (`bpy`, `bmesh`), 헤드리스 실행 (`blender -b <blend> --python <script>`)

## Global Constraints
- 1유닛 = 1m, 원점 = 바닥 중심, 바닥 높이 0. FBX는 Unity용(Forward -Z, Up Y, Apply Transform).
- 바닥 40×38m, 안쪽 벽 6m, 관중석 3단(단당 깊이 6m, +4m), 상단 18m, 아치 띠 22m.
- 렌더 메쉬 50k 삼각형 이하. 오브젝트 `Arena_Render`, `Arena_Collider`. 머티리얼 `Sand`, `Stone`.
- 사용자가 연 `Arena_Colosseo_Map.blend`는 Blender가 닫힌 뒤에만 덮어쓴다.

## Review Focus
- 노멀 방향: 안쪽 벽과 관중석 면이 경기장 쪽을 향해야 한다(Unity 단면 컬링).
- 콜라이더 벽이 렌더 벽 안쪽 면과 일치해야 한다(보이지 않는 벽/관통 방지).
- FBX 축: Unity에서 바닥이 눕고 높이가 +Y.

## Task 1: 생성 스크립트 + 검증
- 파일: `C:/Users/gram/OneDrive/Desktop/Blender/build_colosseo.py`
- 상단 상수로 모든 수치. 타원 오프셋 `P(θ,d) = ((A+d)cosθ, (B+d)sinθ)`로 관중석 프로필을 회전 생성, 아치는 칸마다 기둥 + 반원 스팬드럴.
- 검증: 스크립트가 출력하는 바운딩 박스(가로 약 80m, 높이 약 22.6m), 삼각형 수 < 50k, 노멀 바깥 방향 검사, 위/옆/투시 미리보기 PNG 렌더.
- 결과물: `Assets/_Project/Art/Models/Arena_Colosseo.fbx`, 임시 .blend(스크래치) → 사용자 확인 후 작업 파일로 저장.
