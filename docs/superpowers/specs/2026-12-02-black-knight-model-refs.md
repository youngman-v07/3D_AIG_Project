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
