using System.Collections;
using System.Collections.Generic;
using BossRaid.Common;
using UnityEngine;

namespace BossRaid.Boss
{
    // 거리를 벌린 뒤 일직선으로 돌진한다. 협공에서는 자리 잡기를 기사 쪽이 정하고 돌진만 쓴다.
    public class WolfChargeAttack : WolfAttack
    {
        [SerializeField] private float _maxDistance = 18f;
        [SerializeField] private float _speed = 22f;
        [SerializeField] private float _width = 2f;
        [SerializeField] private float _telegraphTime = 0.9f;
        [SerializeField] private int _damage = 15;
        // 돌진 뒤 바로 다시 돌기 시작하면 미끄러져 멈추는 동작이 보이지 않아, 그 길이만큼 서 있는다.
        [SerializeField, Min(0f)] private float _skidTime = 0.7f;
        // 이보다 가까우면 먼저 backOffDistance까지 물러난다.
        [SerializeField] private float _minStartDistance = 8f;
        [SerializeField] private float _backOffDistance = 10f;
        [SerializeField] private float _prepareTimeout = 1.5f;

        private readonly HashSet<IDamageable> _alreadyHit = new HashSet<IDamageable>();

        public float TelegraphTime => _telegraphTime;

        public override IEnumerator Prepare(Transform target)
        {
            Vector3 away = transform.position - target.position;
            away.y = 0f;
            if (away.magnitude >= _minStartDistance) yield break;

            yield return Wolf.RunTo(target.position + away.normalized * _backOffDistance, _prepareTimeout);
        }

        public override IEnumerator Execute(Transform target)
        {
            return ChargeFrom(target);
        }

        public IEnumerator ChargeFrom(Transform target)
        {
            Wolf.StopMoving();
            // 예고 방향을 시작 시점에 고정해야 보고 피할 수 있다.
            Vector3 direction = target.position - transform.position;
            direction.y = 0f;
            direction = direction.sqrMagnitude > 0f ? direction.normalized : transform.forward;
            transform.rotation = Quaternion.LookRotation(direction);

            float distance = AgentMotion.DashDistance(Agent, direction, _maxDistance);
            Motion.Windup(WolfAction.ChargeWindup, 0, _telegraphTime);
            Telegraph.ShowStrip(Agent.nextPosition, direction, _width, distance);
            yield return Telegraph.Fill(_telegraphTime);
            Motion.Loop(WolfAction.Gallop);
            yield return AgentMotion.Dash(Agent, direction, distance, _speed, _width * 0.5f, TargetMask, _damage, _alreadyHit);
            Motion.Follow(WolfAction.Skid);
            Telegraph.Hide();
            Wolf.StopMoving();
            yield return new WaitForSeconds(_skidTime);
        }
    }
}
