# 진행 상황 (개발자 B)

작성일: 2026-11-17

## 한눈에 보기

Git 저장소 연결과 Unity 프로젝트 첫 커밋까지 끝났다. 보스 코드는 아직 작성하지 않았다.

## 완료한 것

- Unity MCP 연결 확인 (Unity 6000.3.22f1).
- Git 저장소 초기화, `origin`을 이 저장소에 연결.
- Unity용 `.gitignore` 추가 (`Library`, `Temp`, `Logs`, `UserSettings` 제외).
- 첫 커밋 `c38e141`을 `main`에 푸시: `Packages/`, `ProjectSettings/`, `.gitignore`.
- 보스 작업용 `feature/boss` 브랜치 생성.
- 기획서 폴더 구조 중 `Assets/_Project/Scripts/{Player,Boss,Common,UI}`와 `Prefabs`, `Scenes`, `Art`, `Audio` 폴더를 로컬에 생성. 비어 있어서 아직 Git에는 올라가지 않았다.

## 아직 안 한 것

- `Assets/`에 올라간 파일이 없다. 테스트로 만든 `Box` 큐브는 저장하지 않은 씬에만 있고 커밋되지 않았다.
- `IDamageable`, `Health`는 아직 없다. 기획서상 개발자 A가 D1에 만들어 푸시하기로 되어 있다.
- 보스 상태머신, NavMeshAgent 추적, 공격 패턴 3개, GameManager, 결과 UI는 시작 전이다.
- Asset Serialization(Force Text)과 Meta Files(Visible) 설정은 확인하지 않았다.
- NavMesh 베이크용 `com.unity.ai.navigation` 패키지는 설치하지 않았다.

## 개발자 A에게 요청

- `IDamageable`과 `Health`(`OnDamaged`, `OnDeath` 이벤트)를 푸시해 주세요. 보스는 같은 시그니처로 연결한다.
  ```csharp
  public interface IDamageable
  {
      void TakeDamage(int amount, Vector3 hitPoint);
  }
  ```
- 같은 파일을 동시에 만들면 충돌하므로, 올리기 전에 알려 주세요.

## 다음 작업 (B)

1. `IDamageable`, 임시 `Health` 확인 또는 작성
2. `BossController` 상태머신과 NavMeshAgent 추적 (HP 500)
3. `Scene_BossTest` 씬에서 보스 동작 확인
4. 공격 패턴 3개, GameManager, 결과 UI

## 협업 메모

- 브랜치: A는 `feature/player`, B는 `feature/boss`. `main`은 항상 실행되는 상태로 둔다.
- 씬: A는 `Scene_PlayerTest`, B는 `Scene_BossTest`, 통합 씬 `Scene_Arena`는 한 명만 편집한다. 담당자는 미정.
- Unity 버전은 팀원 모두 6000.3.22f1로 맞춰 주세요.
