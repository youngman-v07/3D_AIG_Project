using System.Collections;
using UnityEngine;

namespace BossRaid.Boss
{
    public abstract class BossPattern : MonoBehaviour
    {
        // 패턴마다 빈틈 길이가 달라서 패턴이 직접 들고 있고, BossController는 읽기만 한다.
        [SerializeField] private float _recoverTime = 1.5f;

        // 패턴마다 공격을 시작하는 거리가 달라 패턴이 직접 들고 있고, BossController는 읽기만 한다.
        [SerializeField, Min(0f)] private float _attackRange = 6f;

        // 돌진처럼 결과(벽 충돌 여부)에 따라 빈틈이 달라지는 패턴이 덮어쓸 수 있게 virtual로 둔다.
        public virtual float RecoverTime => _recoverTime;
        public float AttackRange => _attackRange;

        // 바위 던지기처럼 가까이서 쓰면 어색한 패턴만 덮어써서 최소 거리를 둔다. 나머지 패턴은 거리 제한이 없다.
        public virtual float MinRange => 0f;

        // 재사용 대기나 협력 상대의 기절처럼 지금 쓸 수 없는 패턴만 덮어쓴다.
        public virtual bool IsAvailable => true;

        // 예고 → 실행까지를 코루틴 하나로 돌려, 컨트롤러가 끝나는 시점을 기다릴 수 있게 한다.
        public abstract IEnumerator Execute(Transform target);

        // 사망이나 게임 종료로 Execute 코루틴이 중간에 끊기면 패턴이 스스로 정리할 기회가 없어서 컨트롤러가 대신 부른다.
        public virtual void Cancel() { }
    }
}
