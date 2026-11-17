# BOSS RAID ARENA — 프로젝트 규약

> 이 파일은 Claude Code가 이 프로젝트에서 작업할 때 자동으로 읽는 컨텍스트다.
> 규약이 바뀌면 여기부터 고친다. 기획 내용은 `BossRaid_Plan.md`가 기준이다.

---

## 프로젝트 개요

3D 3인칭 1인 보스 아레나 액션. 2주, 2인 개발(개발자 A: 플레이어, 개발자 B: 보스). 보스 1마리를 처음부터 끝까지 클리어할 수 있는 상태가 목표이며, 한 판은 3~5분이다.

**코어 루프**: 보스 공격 예고 → 회피 → 빈틈에 공격 → 보스 처치 (욕심내면 반격당함)

---

## 환경

- **Unity 6.3 LTS (6000.3.x)** — 이 버전 기준으로만 코드를 작성할 것
- **URP** (Universal Render Pipeline)
- **Input System (신규)** — 레거시 `Input.GetKey` 계열 사용 금지
- 대상 플랫폼: Windows Standalone
- **Unity AI Assistant 패키지는 이 프로젝트에 설치하지 않는다.** 설치를 제안하지 말 것
  (MCP for Unity와 `System.Collections.Immutable` 버전이 충돌한다)

---

## 코딩 규약

### 네이밍
- 네임스페이스: `BossRaid.Player` / `BossRaid.Boss` / `BossRaid.Common` / `BossRaid.UI`
- private 필드: `_camelCase` + `[SerializeField]`
- **public 필드 금지** — 필요하면 프로퍼티를 쓸 것
- 클래스·메서드: `PascalCase`, 지역 변수·매개변수: `camelCase`

### 성능
- `Update()` 안에서 `GetComponent` / `Find` / `FindObjectOfType` 계열 호출 **금지**
  → `Awake()`에서 캐싱할 것
- `Update()` 안에서 문자열 연결(`+`) 금지
- 프레임마다 생성/파괴가 반복되는 오브젝트는 풀링 대상으로 표시할 것

### 설계
- **매직 넘버 금지** → `[SerializeField]` 또는 `ScriptableObject`로 노출 (기획서의 수치는 모두 초기값이며 인스펙터에서 조정한다)
- UI는 폴링하지 말고 **C# 이벤트 구독**으로 갱신할 것
- 이벤트를 구독했으면 `OnDisable` / `OnDestroy`에서 **반드시 구독 해제**할 것
- 하나의 클래스는 하나의 책임만 가진다. 애매하면 나에게 먼저 물어볼 것
- 비동기·지연 처리는 **코루틴으로 통일**한다. 코루틴 대신 `async`/`await`를 쓰지 말 것

### 주석
- 주석은 **"왜"만** 작성한다. "무엇"은 코드로 표현한다
- 자동 생성된 장황한 XML 주석 블록을 넣지 말 것

### 디버그 로그
- `Debug.Log` 계열은 **개발 중에만** 남긴다. **커밋 전에 반드시 지울 것**

---

## 공용 규칙 (A와 B의 접점)

두 사람이 만나는 지점은 데미지 주고받기 하나뿐이다. 아래 규칙을 지키면 서로의 코드를 몰라도 합칠 수 있다.

```csharp
public interface IDamageable
{
    void TakeDamage(int amount, Vector3 hitPoint);
}
```

- `Health` 컴포넌트는 `IDamageable`을 구현하고 `OnDamaged`, `OnDeath` 이벤트를 제공한다. 개발자 A가 만들고 B는 그대로 재사용한다.
- 좌표와 단위: 1유닛 = 1m, 전방 = +Z축, 아레나 바닥 높이 = 0
- 타격 판정: 공격자는 자신의 공격 판정(트리거 콜라이더)에 닿은 대상의 `IDamageable`을 호출한다. **한 번의 공격은 대상당 1회만 데미지**를 준다.
- 승리·패배: `GameManager`(B)가 플레이어와 보스의 `OnDeath`를 구독한다.
- 공개 API와 이벤트 시그니처는 상대와 합의 없이 바꾸지 않는다.

| 레이어 | 용도 | 충돌 대상 |
|---|---|---|
| Player | 플레이어 몸체 | Arena, BossAttack |
| Boss | 보스 몸체 | Arena, PlayerAttack |
| PlayerAttack | 대검 공격 판정 | Boss |
| BossAttack | 보스 공격 판정 | Player |
| Arena | 바닥과 벽 | Player, Boss |

---

## 디렉터리 구조와 담당

```
Assets/_Project/
  Scripts/
    Player/     [A] 이동, 카메라, 공격, 회피
    Boss/       [B] 보스 상태머신, 공격 패턴, 추적
    Common/     [공용] Health, IDamageable, GameManager
    UI/         [B] HP 바, 결과 화면
  Prefabs/      플레이어, 보스, 이펙트
  Scenes/       Scene_PlayerTest [A], Scene_BossTest [B], Scene_Arena [통합 담당 1명]
  Art/
  Audio/
```

새 스크립트는 반드시 위 폴더 중 하나에 배치한다. `Assets/` 루트에 두지 말 것. 자신의 담당 폴더 밖 파일은 먼저 물어보고 수정한다.

---

## Git 규칙

- `main`은 항상 실행되는 상태로 둔다. 직접 커밋하지 않는다.
- A는 `feature/player`, B는 `feature/boss`에서 작업하고 하루 1회 이상 main에 합친다.
- 씬은 사람별로 나눈다. `Scene_Arena`는 통합 담당 1명만 편집한다.
- 변경은 씬이 아니라 **프리팹**에 남긴다.
- 커밋과 푸시는 사용자가 요청할 때만 한다.

---

## 작업 규칙 (중요)

1. **한 번에 파일 1~2개만 수정한다.** 여러 시스템을 한꺼번에 만들지 말 것
2. **씬 오브젝트를 임의로 생성·삭제하지 않는다.** 필요하면 먼저 물어보고, 허락 없이는 절차만 안내할 것
3. 코드를 작성한 뒤에는 **반드시 컴파일 에러를 확인**한다 (MCP의 콘솔 읽기 도구 사용)
4. 기존 코드가 있으면 **먼저 읽고 스타일을 맞춘다**
5. **확실하지 않은 API는 추측하지 말고 나에게 먼저 물어본다**
6. 리팩터링 시에는 **공개 API와 이벤트 시그니처를 유지**하고, 변경 전후 차이를 요약해 설명할 것
7. 큰 기능은 구현 전에 **2~3가지 설계안을 장단점과 함께 제시**한다. 선택은 내가 한다
8. 필수 기능이 끝나기 전에는 권장 기능(스태미나, 2페이즈 등)에 손대지 않는다.

---

## MCP 사용 범위

| 작업 | 방식 |
|---|---|
| C# 스크립트 작성·수정 | **파일 직접 편집** (변경 내역이 보이도록) |
| 콘솔 에러 읽기, 컴파일 확인 | **MCP 도구 사용** |
| 씬 오브젝트 배치, 컴포넌트 연결 | **MCP 도구 사용** (단, 사전에 물어볼 것) |
| 프리팹·머티리얼 생성 | MCP 도구 사용 |
| 플레이 테스트 판정 | **사람이 한다. AI가 "잘 동작합니다"라고 단정하지 말 것** |

MCP 연결이 끊기면 파일 기반으로 폴백하고, 씬 작업은 절차만 안내할 것.

---

## 하지 말아야 할 것

- 요청하지 않은 기능을 "이것도 있으면 좋을 것 같아서" 추가하기
- 테스트하지 않은 코드를 "동작합니다"라고 단정하기
- 한 번에 5개 이상의 파일 생성하기
- `Assets/` 밖의 파일(ProjectSettings, Packages/manifest.json) 임의 수정하기
- Unity AI Assistant 관련 패키지 설치 제안하기
