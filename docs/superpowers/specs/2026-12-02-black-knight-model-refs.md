# 흑기사 모델링 참고 자료 (설계 6단계용, 아직 설계 아님)

2026-12-02에 사용자가 대화로 보낸 참고 이미지의 요약이다. 모양은 아직 정하지 않았고, 단계별 렌더를 비교해 고른다.
원본은 `res/`에 있는 것으로 보인다(파일과 대조하지 않음: `Medieval fantasy armor, Vitalii Shevchenko.gif`, `Topology.jpeg`, `Leg low poly tip.jpeg`, `🗡️KNIGHT🗡️.jpeg`, `god's bodyguard.jpeg`, `다운로드*.jpeg` 등).

## 토폴로지·구조
- 판금 갑옷 기사 와이어프레임: 투구(볏), 겹친 어깨판, 흉갑 문장, 천 치마와 망토, 장갑·정강이받이, 한손검과 방패. 갑옷 판을 덩어리로 나눈 구성.
- 관절 루프: 굽는 부위는 바깥 3줄 / 안쪽 2줄이 좋고, 3/3이나 3/1은 접힐 때 깨진다.
- 손: 시작 → 기본 → 단순 → 중급 → 고급 단계. 저폴리 손 예시 약 364 삼각형.
- 인체 베이스 메시: 몸통·다리·무릎의 루프 흐름.

## 흑기사 분위기
- 검은 갑옷 + 붉은 발광(눈, 가슴 균열), 뿔 달린 투구, 키만 한 대검과 사슬, 해진 망토.
- 검은 판화풍: 문양 새긴 뾰족한 면갑, 검은 말총 장식, 어깨를 덮는 털 망토, 검자루에 두 손을 모은 자세.
- 등에 여러 자루의 검이 꽂힌 거대한 실루엣, 가슴의 붉은 V자 균열, 들쭉날쭉한 외곽.
- 빛나는 룬 문양 갑옷, 푸른 회색 망토, 불타는 쌍검, 붉은 배경.
- 투구 스케치: 아래로 뾰족한 면갑과 겹친 V자 챙, 좁은 눈 틈.

## 모델링 때 쓸 스킬 (이미 설치됨, 2026-12-02 확인)
claude.ai 스킬 검색에는 추가로 나온 것이 없었다.
- 계획·참고 이미지 대조: `blender-director`, `blender-image-to-3d`, `genre-soulslike`, `dark-gritty-mood`
- 기사: `character-artist`, `hard-surface`(판금), `cloth-sim`(망토), `retopology`(관절 루프)
- 늑대: `creature-artist`, `hair-groom`(털)
- 마무리: `uv-workflow`, `materials`, `texture-workflow`, `asset-optimization`, `rigging`, `animation`, `unity-export`, `qa-review`

## 웹 검색 요약 (2026-12-02)
- 관절 루프는 개수보다 위치와 실제로 구부려 본 결과가 중요하다는 의견이 많았다. "바깥 3 / 안 2"를 정리한 문서는 검색에서 확인하지 못했다(근거는 사용자가 준 그림).
  - https://blenderartists.org/t/how-do-i-fix-this-knee-topology/1653202
  - 더 읽을 곳(직접 확인 안 함): http://wiki.polycount.com/wiki/Limb_Topology
- 갑옷: 몸·옷 메시를 복제해 면을 떼어 판금 조각을 만드는 방식(Sebastian Lague, https://rosetta.to/u/sebastianlague/rpg-graphics-e07-armour-blender).
- 늑대: 판매 모델 설명 기준 구성은 걷기·달리기·대기·울부짖기·물기·죽음 클립, Unity는 Generic 리그. 참고할 튜토리얼은 찾지 못했다. Rigify의 Wolf 골격을 출발점으로 쓸 수 있다.

## 늑대 모델·모션 (2026-12-02 사용자 요청)
- 골렘처럼 멋있고 디테일하게 만든다.
- 검 문 늑대 참고: 다크 소울 "잿빛의 늑대 시프", 엘든 링 "라다곤의 붉은 늑대", 포켓몬스터 "자시안".
- 검은 손잡이를 물고, 휘두를 때 머리·목·몸통이 이어져 움직인다.
- 영상 참고 방법: 내장 브라우저에서 YouTube 영상을 원하는 시각에 멈춰 화면을 캡처할 수 있다(2026-12-02 시프 영상으로 확인, https://www.youtube.com/watch?v=uCIOmAuTdfA). 소리와 실시간 움직임은 보지 못하고 정지 프레임만 본다.
- 늑대 비율 참고: https://dimensions.com/element/gray-wolf (어깨 높이 66~84cm, 몸길이 102~183cm, 옆면 선화), 구글 이미지의 늑대 직교 시트(Yolantele "Wolves Orthograph Views" 등). 가슴은 깊고 좁고 앞다리는 가깝게 선다.
- 비율 후보 1단계(2026-12-02): `.superpowers/wolf3d/wolf_proportion.py`, 비교표 `wolf_proportion_sheet.png`. A 시프 원형 / B 중량형 / C 날렵형. 선택 대기.
- 게임 캐릭터 참고(2026-12-02, Bing 이미지 검색에서 눈으로 확인. 내려받지 않음):
  - 시프 3D 모델·피규어: 앞을 낮춘 웅크린 자세, 어깨보다 낮은 머리, 길게 뭉친 거친 털(목·어깨·꼬리), 넓게 벌린 앞발, 가늘고 긴 대검을 가로로 묾.
  - 라다곤의 붉은 늑대: 불꽃처럼 흐르는 긴 털과 꼬리, 빛나는 검, 몸을 크게 휘는 도약 베기.
  - 자시안(검의 왕): 손잡이를 가로로 물고 앞을 낮춘 자세, 크게 뻗는 장식(날개 모양)과 넓은 검.
- Pinterest(kr.pinterest.com)는 검색 결과 위에 로그인 창이 뜬다. 로그인은 사용자가 직접 해야 한다.
- 2단계(2026-12-02): A·B·섞은 안(A 몸 + B 낮은 머리)에 시프의 앞 낮춘 자세와 긴 뭉치 털 적용. `.superpowers/wolf3d/wolf_stance.py`, 비교표 `wolf_stance_sheet.png`. 선택 대기.

## 늑대 3단계: 얼굴 (2026-12-02~03)
- 참고: `.superpowers/wolf3d/refs/`(git 제외, 배포 금지) — 위키미디어 공용 늑대 옆모습·두개골·으르렁 사진, voronart 조각 시트(Behance, 정면·측면), Sketchfab "Great Grey Wolf Sif - Dark Souls Remastered"(Catholomew) 뷰어 캡처.
- 스크립트 `wolf_face.py`: 머리는 리메시하지 않은 각진 메시. 3안 F1 시프 사실형 / F2 으르렁 / F3 노장. 비교표 `wolf_face_sheet.png`, `wolf_face_overlay.png`, `wolf_mouth_compare.png`.
- 사용자 지적으로 입을 ㄷ(위아래 평행)에서 > 모양(입꼬리 경첩에서 벌어지는 아래턱)으로 바꿈. 이전 버전 `wolf_face_v2_boxmouth.py`.
- 얼굴 선택 대기. 남은 약점: 입꼬리가 볼 갈기에 일부 가림, F2 콧등 주름이 돌기처럼 보임, 귀·갈기가 칼날처럼 날카로움, 정면에서 갈기 테두리가 참고보다 약함.
- 2026-12-03: 사용자가 F1·F3 선호, 얼굴·주둥이가 가늘다고 지적. 폭 3단계(현재/넓게/더 넓게) 비교 `.superpowers/wolf3d/wolf_width_{front,front34,side}.png` (스크립트 wolf_width.py). 선택 대기.
- 2026-12-03 머리 확정: F1-1 + 아래턱 K1 쐐기 + 갈기 R1 + 귀 E2L(`wolf_ear.py`, `wolf_ear_candidates.blend`). 다음: 털 색·눈빛, 검 디자인.

- 2026-12-03 털 색·눈빛 비교(`.superpowers/wolf3d/wolf_color.py`, `wolf_color_sheet.png`): W1~W3, B1~B3 중 선택 대기.

- 2026-12-03 색 확정: 1페이즈 W2(털 .42,.43,.46 / 어두움 .14,.15,.18 / 밝음 .80 / 호박눈), 2페이즈 B1(털 .030,.028,.034 / .009 / .085,.080,.095 / 붉은눈). 다음: 검 디자인.

- 2026-12-03 대검 3안(`wolf_sword.py`): S1 늑대왕의 대검, S2 월식검, S3 균열 흑검. 선택 대기.

- 2026-12-03 검 레퍼런스(res/sw*, swr*) 반영: 골격 M1~M3(`wolf_sword_forms.py`), 장식 R1~R3(`wolf_sword2.py`). 선택 대기, 추천 M3+R1.

- 2026-12-03 일식검 칼끝 수정안 T1~T3(`wolf_sword_tip.py`) 선택 대기.

- 2026-12-03 검: 날은 기사칼(곧게 뻗다 비스듬히 모임) 확정 방향, 손잡이 혼합안 K1~K3(`wolf_sword_knight.py`) 선택 대기.

- 2026-12-03 **검 확정: K3 손잡이 + 기사칼 날**(날개 끝은 1페이즈 은색, 2페이즈 붉은 발광). 확정 모델: `.superpowers/wolf3d/wolf_final.py` → `wolf_final.blend`. 다음: 리깅·모션.

- 2026-12-03 검날 연장·뾰족하게: 날 길이 약 4.3→4.9, 칼끝이 모이는 구간 0.95→1.8. `wolf_final.blend` 갱신.

- 2026-12-03 칼날 추가 연장, 칼끝을 곡선으로 연결. 동공 비교(`wolf_eye.py`) 선택 대기: 추천 1페이즈 중간 동공, 2페이즈 동공 없음.

- 2026-12-03 2페이즈 동공 없음 확정. 1페이즈 눈 모으기 A(동공만)/B(눈 위치 eye_x .166) 선택 대기.

- 2026-12-03 **늑대 모델 확정**: 1페이즈 W2 + 모은 동공, 2페이즈 B1 + 동공 없음, K3 일식 기사검(곡선 칼끝). `wolf_final.py` → `wolf_final.blend`. 다음: 리깅·모션.

## 흑기사 1단계: 체형·실루엣 (2026-12-04)
- `.superpowers/knight3d/knight_block.py`(백그라운드 Blender로 실행), 비교표 `knight_block_sheet.png`, 크기 비교 `block_SZ_compare.png`. N1 판금 기사 / N2 흑철 거인 / N3 망토 처형인. 선택 대기.
- 기사 손의 검은 늑대용의 0.62배(약 4.6m). 변신 때 커지는 연출로 할지 미정.

## 흑기사 1단계-2: 비율·화풍 (2026-12-04)
- 사용자: N1 선호, 몸통에 비해 팔다리가 짧아 보임. 원인: 투구가 커서 약 5등신, 치마·타바드가 다리를 덮고, 두 손 자세로 팔이 몸통에 겹침.
- 조사한 기준: 7.5등신 보통, 8~9등신 영웅형(Bart Sears 9등신 도해: 어깨 폭 약 3머리). 머리 꼭대기~가랑이와 가랑이~발바닥을 같게(polycount 의견, 검색 요약으로만 확인). 판금 순서: 흉갑 → fauld → tasset, pauldron → rerebrace → couter → vambrace → gauntlet, cuisse → poleyn → greave → sabaton.
- 영상(정지 화면으로 확인): TomGrave3D 저폴리 기사(정면 스케치에 맞춰 덩어리 → 판) https://www.youtube.com/watch?v=cFJ2BfI6flo , Thomas Potter 저폴리 갑옷(몸 베이스에서 판을 떼어 Solidify·Mirror) https://www.youtube.com/watch?v=C-S0o_mg0No , Baril3D 갑옷(Lattice로 비율 조정) https://www.youtube.com/watch?v=JPRuT4X_LAk
- 비율 후보 `knight_prop.py` → `knight_prop_sheet.png`: P1 7.5 / P2 8 / P3 8.8등신.
- 사용자가 "네가 다루기 좋게 더 캐주얼한 모델링"을 검토해 달라고 함. `knight_casual.py` → `knight_casual_sheet.png`: C1 6등신 선명한 색 / C2 4.5등신 / C3 7등신 큰 덩어리+어두운 색(추천). 현재 플레이어 기사(`Knight.fbx` + BaseColor)는 어두운 사실풍이라 C1·C2 색은 따로 논다. 선택 대기.
- 2026-12-04 사용자는 P1·P2(7.5/8등신)가 멋있다고 함. 혼합안 H(P2 비율 + 팔다리·건틀릿·부츠 키움, 잔장식 정리, 부품 83→65, 삼각형 약 3,500→2,900) `knight_mix.py` → `knight_mix_sheet.png`. P2/H 선택 대기.
- 2026-12-04 **체형 확정: H 혼합안**(P2 8등신 + 큰 덩어리). 2단계 투구 `knight_helm.py` → `knight_helm_sheet.png`: T0 지금 / T1 첨두 면갑 / T2 마왕 뿔 / T3 늑대 투구. 선택 대기.
- 2026-12-04 투구 의견: 앞면은 마음에 드나 너무 튀어나옴, T2 뿔은 좋으나 입(송곳니)은 설계와 맞는지 의문. 조합안 `knight_helm2.py` → `knight_helm2_sheet.png`: M1 첨두 면갑(뒤로 당김)+뿔 / M2 마왕 눈썹·눈+닫힌 면갑+뿔+말총 / M3 기본 면갑+숨구멍+뿔. 선택 대기.
- 2026-12-04 **투구 확정: M1 첨두 면갑 + T2 뿔**. 3단계 어깨판·흉갑 `knight_torso.py` → `knight_torso_sheet.png`: S0 지금 / S1 겹판 기사 / S2 가시 마왕 / S3 왼어깨 늑대 머리 + 털 깃. 선택 대기.
- 2026-12-04 요청: S3 늑대 머리를 완전히 옆을 보게 해서 S1에 붙이기. `knight_torso2.py` → `knight_torso2_sheet.png`의 S4(왼쪽 목 방패는 늑대가 대신함, 털 깃 없음). 확인 대기.
- 어깨 3차(사용자: 늑대 머리는 얹은 느낌이 아니라 어깨 갑옷 그 자체여야 함): 늑대 머리를 어깨판 형태로 다시 제작. W1 덮어쓴 형(주둥이 17°, 아래 겹판 유지) / W2 팔을 무는 형(주둥이 46°, 벌린 턱이 위팔을 감쌈). 오른어깨는 S1 겹판 유지. 선택 대기. 팔을 들 때의 간섭은 리깅에서 확인 필요. 스크립트 `.superpowers/knight3d/knight_torso3.py`.
- 어깨 확정: 왼어깨 W1 덮어쓴 형(늑대 머리 갑옷) + 오른어깨 S1 겹판 + S1 능선 흉갑. 다음 단계: 치마·망토.
- 치마·망토 시안: A0 지금 / A1 겹판 정장(세 겹 허리판, 발목 망토) / A2 해진 전투(갈라진 두 겹 망토) / A3 늑대 모피(털 뭉치 깃, 발톱 허리판, 한쪽으로 긴 망토). 선택 대기. 모피 회색은 모양 확인용 임시색. 망토 윗단은 흉갑·위팔·어깨판 안쪽에 묻힘(걷기·팔 동작은 리깅에서 확인). 스크립트 `.superpowers/knight3d/knight_skirt.py`.
- 치마·망토 확정: A3 늑대 모피. 다음 단계: 색·재질.
- 색 시안: K0 임시 / K1 흑철·황동·진홍(붉은 눈, 은회색 모피, 어깨 늑대 호박눈) / K2 흑철·은·남청(호박눈, 흰 모피) / K3 칠흑·적동·핏빛(검은 모피). 선택 대기. Blender Workbench 단색 확인이며 Unity F1 조명에서는 미확인. 스크립트 `.superpowers/knight3d/knight_color.py`(팔레트 값 포함).
- 색 확정: K1 흑철·황동·진홍. **흑기사 모양 확정**: H 몸 + M1 투구 + 왼어깨 W1 늑대 / 오른어깨 S1 겹판 / S1 흉갑 + A3 늑대 모피 치마·망토 + K1 색. 확정 모델 `.superpowers/knight3d/knight_final.py` → `knight_final.blend`. 다음: 리깅·모션.
- 2026-12-04 리깅 방식 확정: B(뼈대 + Blender 클립). 늑대 뼈대 1차(`.superpowers/wolf3d/wolf_rig.py` → `wolf_rig.blend`, 검은 늑대): 몸 자동 가중치(최대 4), 머리·턱·검은 뼈 하나에 고정, 다리 IK. 베기 자세(대기/준비/타격/뒤/변형 점검) 확인 대기. 남음: 자세 승인 → 클립(대기·달리기·베기·돌진·포효) → 흰 늑대 적용 → 기사 리깅 → Unity 내보내기.
- 2026-12-04 클립 1: 검은 늑대 연속 베기(`.superpowers/wolf3d/wolf_anim_slash.py` → `wolf_anim.blend`, 액션 `Wolf_SlashCombo` 60fps 4.30초, 판정 0.60 / 1.25 / 2.25초, 회전 0.25초, 빈틈 1.8초). 미리보기 `wolf_slash.gif`. 승인 대기. 불일치: 칼끝이 중심에서 약 7.6m까지 닿는데 부채꼴 예고·판정 반경은 6m(원 6.5m는 회전 때 약 6.3m로 맞음). Unity 연결 때 회전은 클립에 있으므로 `WolfBladeComboPattern.Spin`의 코드 회전은 빼야 함(코드 수정 전 확인).
- 2026-12-04 연속 베기 부채꼴 반경을 6m → 7.5m로 확정(칼끝 약 7.6m에 맞춤). 코드 기본값, Scene_KnightTest 값, 설계 문서 반영. 플레이 확인 대기.
- 2026-12-04 클립 2: 3연속 돌진(`.superpowers/wolf3d/wolf_anim_charge.py` → `wolf_anim.blend`). 액션 60fps `Wolf_ChargeWindup` 0.9초 / `Wolf_ChargeTurn` 0.6초 / `Wolf_Gallop` 0.4초 반복 / `Wolf_ChargeSkid` 2.8초(미끄러짐+빈틈). 돌진 거리가 매번 달라 클립을 나눔. 코드는 돌진 사이에 방향을 즉시 돌리므로 Unity에서 짧은 블렌드 필요. 질주 중 칼날은 옆으로 약 3.1m까지 나가며 돌진 띠 반폭은 2m(준비·방향 전환·미끄러짐은 최대 약 6.5m지만 판정 없는 구간). 미리보기 `wolf_charge.gif`(돌진 15m, 게임은 최대 30m). 승인 대기, Unity 미연결.
- 2026-12-04 재제작 시안(비교용, 채택 전): rig-modular-characters 절차를 설치 없이 참고해 고밀도판 `.superpowers/knight3d_v2/knight_hd.py` → `knight_hd.blend`(A-pose, 빈손, 부품 1,444개, 삼각형 약 49만, 절차 질감 EEVEE). 이미지 생성·Tripo 단계는 생략. 게임에 쓰려면 감산·UV·질감 굽기 필요. 확정 모델 `knight_final.blend`는 그대로.
- 2026-12-04 사용자: 덮어쓰기식 재제작은 안 맞음 → 처음부터 새 디자인. 3안 `.superpowers/knight_new/concepts.py` → `concepts_front.png`/`concepts_34.png`/`turn_*.png`: A 월식 서약기사(세로 실루엣, 첨탑 가면, 깨진 월식 고리, 약 2.5만 삼각형) / B 설원 수문장(통투구, 방패 어깨, 흰 늑대 모피, 약 3.8만) / C 송곳니 검객(늑대 주둥이 면갑, 붉은 목도리, 갈라진 코트, 약 2.4만). 검은 기존 일식검 사용. 선택 대기.
- 2026-12-04 의견: A·C 좋음. A는 머리가 기사 같지 않고, C는 날렵하지만 갑옷 느낌이 약함. `.superpowers/knight_new/variants.py`: A + 투구 H1 면갑+붉은 깃털 / H2 첨두 바시넷 / H3 왕관 대투구(`helms.png`, `a_helms_full.png`), C 판금 보강(`c_armor.png`), 비교 `a_vs_c.png`. 선택 대기.
- 2026-12-04 **흑기사 방향 확정: C 판금 보강**(새 디자인). 이전 knight_final 대신 이 안을 발전. 1단계 `.superpowers/knight_new/c_stage.py`: 허리 번들거림 수정 + 목 둘레 S0/S1 목도리 앞/S2 목도리+오른어깨 흰 모피(추천)/S3 모피 깃 (`c_neck_bust.png`, `c_neck_full.png`). 선택 대기.

- S4 (2026-12-04): 사용자 요청 "S2 모피 부분은 그냥 갑옷 대신 모피만 좀더 많이 있는 불균형적 효과를 주자." → 오른어깨 갑옷·날개판을 없애고 흰 모피만 크게 덮음(목 옆 갈기, 등으로 흘러내림). 왼어깨는 겹판+가시 유지. 약 6.7만 삼각형. 스크립트 `.superpowers/knight_new/c_stage.py -- S4`. 사용자 확인 대기.

- 2026-12-04: S4(오른어깨 모피) 사용자 확정("확정, 투구로"). 투구 시안 H0(지금) / H1 면갑 늑대투구 / H2 첨두 사냥개투구 / H3 늑대 머리 덮어쓴 투구. 스크립트 `.superpowers/knight_new/h_stage.py -- H0|H1|H2|H3`. 선택 대기.

- 2026-12-04: 투구 **H1 면갑 늑대투구 확정**. 옷깃을 낮춤(투구 아랫부분 노출). 코트·하체 시안 L0(지금) / L1 찢긴 긴 코트 / L2 오른허리 모피·늑대 꼬리 / L3 판금 치마·긴 휘장. 스크립트 `.superpowers/knight_new/l_stage.py -- L0|L1|L2|L3`. 선택 대기.

- 2026-12-04: 코트·하체 **L2 오른허리 모피·늑대 꼬리 확정**. 색·장식 시안 P0(지금) / P1 황동·진홍 / P2 은·월광(푸른 눈·남색 천) / P3 흑철·핏빛. 장식 금속은 안마다 하나로 통일, 이빨은 뼈 빛, 일식검 색은 유지. 스크립트 `.superpowers/knight_new/p_stage.py -- P0|P1|P2|P3`. 선택 대기.

- 2026-12-04: 색 **P1 황동·진홍 확정**. 리그 1차 `.superpowers/knight_new/knight_rig.py` → knight_rig.blend (뼈 45개, 변형 40, 메시 4개: Body/Fur/Cloth/Sword, 정점당 영향 3 이하, 다리 IK+폴). 극단 자세 5개(휴식·검 머리 위·런지·비틀기·무릎)에서 IK 틈·바닥 관통 없음. 삼각형 약 10.6만 중 모피 7.9만: Unity 전에 줄여야 함. 휴식 자세는 전투 자세.

- 2026-12-04 대기 자세의 검: 사용자 요청 "G1으로 하고 싶으면 G2손 상태로 발꿈치를 뒤로 뺴는 형식으로 하면 좋을것 같아. 지금 G1은 손목이 이상해." (발꿈치=팔꿈치로 해석). G2 손목 그대로 + 팔꿈치 뒤: G3(칼끝 거의 수평) / G4(팔꿈치 더 뒤, 칼끝 15도 아래). `.superpowers/knight_new/grip2.py`. 선택 대기.

- 2026-12-04: 사용자 지적 "손 자체가 지금 손가락이 밭았족으로 가있는데? 검이랑 손잡이 180도 회전시켜봐." → 오른주먹+검을 손잡이 축으로 180도 회전(knight_rig.py의 flip). 손등이 바깥, 손가락이 몸 쪽. 이전 파일 knight_rig_before_fist.blend. G3/G4 선택 대기.

- 2026-12-04: 왼손 확인 요청("반대쪽 손도 이상한지 확인해."). 왼주먹이 오른손 모양이고 손가락이 손목 쪽이었다 → 좌우를 뒤집어 마디를 앞, 손등을 바깥으로 맞추고 발톱 3개를 마디 줄(세로)로 옮김. knight_rig.py. 이전 파일 knight_rig_before_lfist.blend.

- 2026-12-04: 대기 자세 **G4 확정**. 클립 1차 `.superpowers/knight_new/knight_anim.py` → knight_anim.blend, 60fps 액션 `Knight_Idle`(2.60초 반복) / `Knight_Walk`(1.00초 반복, 3m/s) / `Knight_Combo`(4.50초, 판정 0.80·1.50·2.70초, `KnightComboPattern` 수치 기준). 검 최저 높이: 걷기 0.98m, 베기 0.09m. 타격 순간 칼끝 거리 4.94/4.78/5.35m (예고 4.5/4.5/5.5m). 타격 자세의 손목은 대기보다 최대 27도 더 꺾임. 사용자 확인 대기, Unity 미연결.
- 2026-12-04: 오른팔꿈치 부품 `Couter2-1`이 왼팔 뼈에 붙던 리그 오류 수정(knight_rig.py의 좌우 판별). 리그·클립 다시 생성, 떠 있는 조각 검사(loose.py, 대기·3타 예고)에서 없음. 미리보기 `.superpowers/knight_new/anim_Idle.gif`·`anim_Walk.gif`·`anim_Combo.gif`.
- 2026-12-04 걷기 수정: 사용자 "다리 움직임은 큰데 상의쪽 움직임이 너무 점잔타는 감상이 생김." → 골반·가슴 반대 비틀림(±10/±15도), 좌우 체중 이동 ±13cm, 상하 ±8.5cm, 기울기·어깨 들썩임, 빈 팔 크게 젓기(±26도), 검 팔 출렁임, 목도리·꼬리 흔들림 확대. 검 최저 1.09m, IK 틈 0. 이전판 `.superpowers/knight_new/walk_v1/`. 확인 대기.
- 2026-12-04 걷기 승인("좋아, 다음 동작"). 클립 2차 `knight_anim.py`: `Knight_Wave`(2.20초, 1.00초 발사, 검을 몸 뒤로 낮게 끌었다가 허리 높이 쓸기) / `Knight_Leap`(3.30초, 0.39초 이륙, 1.30초 착지·검 박힘, 2.62초 당김, 3.00초 뽑기; 루트 이동·높이는 코드 `AgentMotion.Leap`가 담당). 착지 칼끝 중심에서 4.35m, 바닥 아래 최대 0.67m(박힌 연출). 협공은 검기 클립 재사용. 확인 대기.
- 2026-12-04 도약 내려찍기: 사용자 "그립 이나 검을 각도 같은것이 아쉽네." → 그립 시안 A 양손 정수 / B 양손 역수 내리꽂기 / C 한 손 크게 (`.superpowers/knight_new/leap_grip.py`, leap_opt_air.png·leap_opt_land.png·leap_opt_hand.png). 추천 B. 선택 대기, 클립 미반영.
- 2026-12-04 도약 내려찍기 그립 **B 역수 내리꽂기 확정**, `Knight_Leap` 다시 제작: 0~0.30초 고쳐 쥠(역수 양손), 0.88초 치켜듦, 1.30초 착지·박힘(칼끝 루트 앞 약 1.85m = 예고 원 중심, 깊이 1.5m), 2.30~2.62초 당김, 2.96초 뽑음, 3.30초 G4 복귀. 왼손은 프레임마다 손잡이에 맞춤(최대 어긋남 3.4cm). 이전판 `knight_anim_before_B.py`, `leap_v1/`. 확인 대기.
- 2026-12-04 도약(역수) 승인. `Knight_Fall`(1.50초, 변신 컷신 첫 장면): 0~0.62초 휘청, 0.86초 검 치켜듦, 1.05초 루트 앞 약 1.6m에 수직으로 꽂음(코드 `_swordAheadDistance` 1.5), 1.24초 무릎, 1.50초 무너짐(왼손은 늘어짐, 오른손은 검). Unity 연결 때 `KnightPhase.KnightFalls`의 몸 기울임(`_fallenAngles`, `_fallenDrop`)은 클립과 겹치므로 빼야 함(수정 전 확인), 꽂힌 검 소품 자세도 맞춰야 함. 확인 대기. 기사 클립 6개: Idle, Walk, Combo, Wave, Leap, Fall.

- 2026-12-04 Knight_Fall 을 1.5초에서 3.0초로 늘림(사용자 요청 "3초 정도로 여유롭게"). 휘청 0~1.2초(이동 겸), 검 치켜듦 1.8초, 꽂기 2.1초, 무릎 2.45초, 일어서려 함 2.7초, 무너짐 3.0초. 게임 컷신 `KnightPhase._fallTime` 도 3(코드 기본값·Scene_KnightTest). 코드의 WalkPortion .4(=1.2초)·SwordPlantAt .7(=2.1초)이 클립과 맞는다.
- 2026-12-04 Knight_Fall 3.0초 버전 사용자 확정("좋아, 확정"). 흑기사 클립 6종(대기·걷기·연속 베기·검기·도약 내려찍기·쓰러짐)이 모두 Blender 단계에서 정해짐. 남은 것: Unity 이식, 늑대.
- 2026-12-04 모피 확정 K2 "갈라진 뭉치"(사용자 "K2로 확정"). 가닥 묶음 169개를 끝이 셋인 덩어리 507개로 바꿈, 모피 7.9만 → 1.7만 삼각형, 전체 약 4.5만. `knight_fur.py` 를 `knight_rig.py` 가 적용. 비교안: 단면 감량 A/B/C, 덩어리 K1/K3.
- 2026-12-04 K2 적용 후 클립 6종 재렌더(검 수치 동일). 남은 결함: 쓰러짐 끝에서 꼬리 모피가 바닥 아래 최대 0.6m(가닥 모피 때도 같음).
- 2026-12-04 꼬리·자락 바닥 파고듦 수정(`knight_anim.py` `lay_on_floor`). 3프레임 간격 재측정에서 모피·천은 6개 클립 모두 바닥 아래 0.04m 이상 없음. 쓰러짐 중 발·정강이 갑옷은 최대 0.09m 닿음. 이전본 `knight_anim_before_floor.py`.
- 2026-12-04 Unity 이식(에셋만): `.superpowers/knight_new/knight_export.py` 로 2048 아틀라스 3장(Base / MetallicSmoothness / Emission)을 굽고 FBX 내보냄. `Art/Models/BlackKnight.fbx`(45128 tris, 뼈 45, Generic, 클립 6종, Idle·Walk 루프, 앞 +Z), `Art/Textures/BlackKnight/`, `Art/Materials/M_BlackKnight.mat`. 재불러오기 뼈 위치 차 0. 아직 남음: Animator, 보스 코드·컷신 연결, 꽂힌 검 소품 정렬(앞 약 1.6m, 수직), 임시 몸체 교체(씬 변경은 먼저 질문).
- 2026-12-04 늑대 남은 동작 초안(`.superpowers/wolf3d/wolf_anim_more.py` → `wolf_anim_all.blend`): 검은 늑대 Idle·Run·Leap·Sink·Emerge·Howl·TakeSword, 하얀 늑대 Idle·Run·Windup·Gallop·Skid·Pounce·Stagger. FBX·텍스처는 `wolf_export.py -- black|white` → `.superpowers/wolf3d/export/`. 미리보기 `wolf_white_sheet.png`, `wolf_black_new_sheet.png`. 사용자 확인 대기, Unity 미반입.
