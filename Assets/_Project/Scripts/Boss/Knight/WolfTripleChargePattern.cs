using System.Collections;
using System.Collections.Generic;
using BossRaid.Common;
using UnityEngine;
using UnityEngine.AI;

namespace BossRaid.Boss
{
    // 검은 늑대: 방향을 새로 잡아 세 번 돌진하고 마지막에 미끄러진다.
    [RequireComponent(typeof(NavMeshAgent))]
    public class WolfTripleChargePattern : GatedPattern
    {
        private const float MinSlideSpeedRatio = 0.1f;

        // 원소 수가 돌진 횟수다. 첫 번째만 길게 두어 패턴이 시작됐음을 읽게 한다.
        [SerializeField] private float[] _telegraphTimes = { 0.9f, 0.6f, 0.6f };
        [SerializeField] private float _maxDistance = 30f;
        [SerializeField] private float _speed = 28f;
        [SerializeField] private float _width = 4f;
        [SerializeField] private int _damage = 22;
        [SerializeField] private float _slideDistance = 4f;
        [SerializeField] private GroundTelegraph _telegraph;

        private readonly HashSet<IDamageable> _alreadyHit = new HashSet<IDamageable>();
        private NavMeshAgent _agent;
        private WolfMotion _motion;

        private void Awake()
        {
            _agent = GetComponent<NavMeshAgent>();
            _motion = GetComponent<WolfMotion>();
        }

        public override IEnumerator Execute(Transform target)
        {
            yield return Gate.Acquire(this);

            Vector3 direction = transform.forward;
            for (int i = 0; i < _telegraphTimes.Length; i++)
            {
                float telegraphTime = _telegraphTimes[i];
                // 돌진마다 방향을 새로 잡되, 예고 중에는 고정한다.
                FaceFlat(target.position);
                direction = transform.forward;
                float distance = AgentMotion.DashDistance(_agent, direction, _maxDistance);

                // 첫 돌진은 몸을 낮추며 모으고, 그다음부터는 미끄러지며 방향을 트는 동작이다.
                _motion.Windup(i == 0 ? WolfAction.ChargeWindup : WolfAction.ChargeTurn, 0, telegraphTime);
                _telegraph.ShowStrip(GroundPosition, direction, _width, distance);
                yield return _telegraph.Fill(telegraphTime);
                _motion.Loop(WolfAction.Gallop);
                yield return AgentMotion.Dash(_agent, direction, distance, _speed, _width * 0.5f, TargetMask, _damage, _alreadyHit);
                _telegraph.Hide();
            }

            Gate.Release(this);
            _motion.Follow(WolfAction.Skid);
            yield return Slide(direction);
        }

        protected override void Cleanup()
        {
            _telegraph.Hide();
            _motion.Rest();
        }

        // 급정거 대신 미끄러지며 멈춰야 긴 빈틈이 시작된 것이 보인다. 데미지는 없다.
        private IEnumerator Slide(Vector3 direction)
        {
            float travelled = 0f;
            while (travelled < _slideDistance)
            {
                float ratio = Mathf.Max(MinSlideSpeedRatio, Mathf.Sqrt(1f - travelled / _slideDistance));
                float step = Mathf.Min(_speed * ratio * Time.deltaTime, _slideDistance - travelled);
                _agent.Move(direction * step);
                travelled += step;
                yield return null;
            }
        }
    }
}
