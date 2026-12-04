using System.Collections;
using UnityEngine;
using UnityEngine.AI;

namespace BossRaid.Boss
{
    // 하얀 늑대의 공격 하나. 실행과 중단은 WolfCompanion이 지휘한다.
    [RequireComponent(typeof(WolfCompanion))]
    public abstract class WolfAttack : MonoBehaviour
    {
        [SerializeField] private LayerMask _targetMask;
        // 협공은 기사 예고와 동시에 뜨므로 공격마다 자기 예고를 가진다.
        [SerializeField] private GroundTelegraph _telegraph;

        protected LayerMask TargetMask => _targetMask;
        protected GroundTelegraph Telegraph => _telegraph;
        protected WolfCompanion Wolf { get; private set; }
        protected NavMeshAgent Agent { get; private set; }
        protected WolfMotion Motion { get; private set; }

        protected virtual void Awake()
        {
            Wolf = GetComponent<WolfCompanion>();
            Agent = GetComponent<NavMeshAgent>();
            Motion = GetComponent<WolfMotion>();
        }

        // 자리를 잡는 동안에는 예고가 없으므로 예고 잠금을 잡기 전에 실행한다.
        public virtual IEnumerator Prepare(Transform target)
        {
            yield break;
        }

        public abstract IEnumerator Execute(Transform target);

        // 기절이나 게임 종료로 끊기면 예고와 자세를 치운다.
        public virtual void Cancel()
        {
            _telegraph.Hide();
            Motion.Rest();
        }
    }
}
