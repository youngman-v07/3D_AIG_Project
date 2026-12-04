using System.Collections;
using System.Collections.Generic;
using BossRaid.Common;
using UnityEngine;

namespace BossRaid.Boss
{
    // 플레이어 뒤로 돌아가 덮친다. 원이 꽉 차는 순간 내려앉는다.
    public class WolfPounceAttack : WolfAttack
    {
        private const float HitHeight = 1f;

        [SerializeField] private float _behindDistance = 6f;
        [SerializeField] private float _radius = 2.5f;
        [SerializeField] private float _telegraphTime = 0.8f;
        [SerializeField] private int _damage = 15;
        [SerializeField] private float _jumpHeight = 2.5f;
        [SerializeField, Range(0f, 0.9f)] private float _takeOffAt = 0.35f;
        // 착지한 몸이 플레이어와 겹치지 않도록 원의 중심보다 이만큼 앞에 내려선다.
        [SerializeField, Min(0f)] private float _landShort = 1.2f;
        [SerializeField] private float _navSearchRadius = 3f;
        [SerializeField] private float _prepareTimeout = 1.5f;
        // 착지 자세에서 몸을 추스르는 동작이 끝날 때까지 서 있는다.
        [SerializeField, Min(0f)] private float _landTime = 0.5f;

        private readonly HashSet<IDamageable> _alreadyHit = new HashSet<IDamageable>();
        private float _restOffset;

        protected override void Awake()
        {
            base.Awake();
            _restOffset = Agent.baseOffset;
        }

        public override IEnumerator Prepare(Transform target)
        {
            yield return Wolf.RunTo(target.position - target.forward * _behindDistance, _prepareTimeout);
        }

        public override IEnumerator Execute(Transform target)
        {
            // 착지점을 예고 시작 순간에 고정해야 원을 보고 빠져나갈 수 있다.
            Vector3 spot = AgentMotion.OnNavMesh(target.position, _navSearchRadius, Agent.nextPosition);
            Vector3 toSpot = spot - Agent.nextPosition;
            toSpot.y = 0f;
            if (toSpot.sqrMagnitude > 0f) transform.rotation = Quaternion.LookRotation(toSpot);
            float travel = Mathf.Max(0f, toSpot.magnitude - _landShort);
            Vector3 landing = AgentMotion.OnNavMesh(Agent.nextPosition + toSpot.normalized * travel, _navSearchRadius, spot);

            Motion.Windup(WolfAction.Leap, 0, _telegraphTime);
            Telegraph.ShowCircle(spot, _radius);
            yield return AgentMotion.Leap(Agent, landing, _telegraphTime, _jumpHeight, _restOffset, Telegraph.SetFill, _takeOffAt);

            Motion.Strike();
            _alreadyHit.Clear();
            HitArea.Circle(spot + Vector3.up * HitHeight, _radius, TargetMask, _damage, _alreadyHit);
            Telegraph.Hide();
            Wolf.StopMoving();
            yield return new WaitForSeconds(_landTime);
        }

        public override void Cancel()
        {
            base.Cancel();
            // 도약 중에 끊기면 몸이 공중에 남는다.
            Agent.baseOffset = _restOffset;
        }
    }
}
