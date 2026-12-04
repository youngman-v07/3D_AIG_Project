using System.Collections;
using System.Collections.Generic;
using BossRaid.Common;
using UnityEngine;
using UnityEngine.AI;

namespace BossRaid.Boss
{
    // 플레이어가 있던 자리로 뛰어올라 내려찍는다. 원이 꽉 차는 순간 착지한다.
    [RequireComponent(typeof(NavMeshAgent))]
    public class KnightLeapPattern : GatedPattern
    {
        private const float HitHeight = 1f;

        [SerializeField] private float _radius = 4f;
        [SerializeField] private float _telegraphTime = 1.3f;
        [SerializeField] private int _damage = 30;
        [SerializeField] private float _jumpHeight = 4f;
        // 예고 시간 중 이 비율까지는 웅크려 검을 드는 준비 동작이다.
        [SerializeField, Range(0f, 0.9f)] private float _takeOffAt = 0.3f;
        // 착지한 몸이 플레이어와 겹치지 않도록, 검이 닿는 원의 중심보다 이만큼 앞에 내려선다.
        [SerializeField, Min(0f)] private float _landShort = 1.8f;
        [SerializeField] private float _navSearchRadius = 4f;
        [SerializeField] private GroundTelegraph _telegraph;

        private readonly HashSet<IDamageable> _alreadyHit = new HashSet<IDamageable>();
        private NavMeshAgent _agent;
        private KnightMotion _motion;
        private float _restOffset;

        private void Awake()
        {
            _agent = GetComponent<NavMeshAgent>();
            _motion = GetComponent<KnightMotion>();
            _restOffset = _agent.baseOffset;
        }

        public override IEnumerator Execute(Transform target)
        {
            yield return Gate.Acquire(this);

            // 착지점을 예고 시작 순간에 고정해야 원을 보고 빠져나갈 수 있다.
            Vector3 spot = AgentMotion.OnNavMesh(target.position, _navSearchRadius, GroundPosition);
            FaceFlat(spot);
            Vector3 toSpot = spot - GroundPosition;
            toSpot.y = 0f;
            float travel = Mathf.Max(0f, toSpot.magnitude - _landShort);
            Vector3 landing = AgentMotion.OnNavMesh(GroundPosition + toSpot.normalized * travel, _navSearchRadius, spot);

            _telegraph.ShowCircle(spot, _radius);
            _motion.Windup(KnightAction.Leap, 0, _telegraphTime);
            yield return AgentMotion.Leap(_agent, landing, _telegraphTime, _jumpHeight, _restOffset, _telegraph.SetFill, _takeOffAt);

            // 빈틈 동안 검이 바닥에 박혀 있어야 지금이 때릴 때라는 것이 보인다.
            _motion.Strike();
            _alreadyHit.Clear();
            HitArea.Circle(spot + Vector3.up * HitHeight, _radius, TargetMask, _damage, _alreadyHit);
            _telegraph.Hide();
            Gate.Release(this);
        }

        protected override void Cleanup()
        {
            _telegraph.Hide();
            _motion.Rest();
            // 도약 중에 끊기면 몸이 공중에 남는다.
            _agent.baseOffset = _restOffset;
        }
    }
}
