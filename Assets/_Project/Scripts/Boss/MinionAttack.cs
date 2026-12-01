using System.Collections;
using UnityEngine;

namespace BossRaid.Boss
{
    // 미니언 공격 한 종류. MinionController가 사거리와 쿨다운을 읽고, 예고부터 타격까지는 Execute 코루틴 하나로 돈다.
    public abstract class MinionAttack : MonoBehaviour
    {
        public abstract float AttackRange { get; }
        public abstract float Cooldown { get; }

        public abstract IEnumerator Execute(Transform target);

        // 사망이나 게임 종료로 Execute가 중간에 끊기면 예고 표시를 스스로 지울 기회가 없어 컨트롤러가 대신 부른다.
        public virtual void Cancel() { }
    }
}
