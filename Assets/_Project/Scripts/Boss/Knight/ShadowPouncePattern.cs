using System.Collections;
using System.Collections.Generic;
using BossRaid.Common;
using UnityEngine;
using UnityEngine.AI;

namespace BossRaid.Boss
{
    // 검은 늑대: 그림자로 가라앉아 플레이어 발밑에서 솟는다. 원은 따라오다 멈춘 뒤에 차오른다.
    [RequireComponent(typeof(NavMeshAgent))]
    public class ShadowPouncePattern : GatedPattern
    {
        private const float HitHeight = 1f;

        [SerializeField] private float _radius = 3.5f;
        // 몸이 바닥으로 꺼지는 동작을 보여 준 뒤에 숨긴다. 가라앉기 클립 길이에 맞춘다.
        [SerializeField, Min(0f)] private float _sinkTime = 0.35f;
        [SerializeField] private float _followTime = 1.2f;
        [SerializeField] private float _fillTime = 0.6f;
        [SerializeField] private int _damage = 28;
        [SerializeField] private float _navSearchRadius = 4f;
        [SerializeField] private GroundTelegraph _telegraph;
        // 가라앉은 동안 숨기고 맞지 않게 하는 몸.
        [SerializeField] private Renderer[] _bodyRenderers;
        [SerializeField] private Collider[] _bodyColliders;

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

            _motion.Loop(WolfAction.Sink);
            yield return new WaitForSeconds(_sinkTime);
            SetBodyVisible(false);
            Vector3 spot = AgentMotion.OnNavMesh(target.position, _navSearchRadius, GroundPosition);
            _telegraph.ShowCircle(spot, _radius);
            float elapsed = 0f;
            while (elapsed < _followTime)
            {
                elapsed += Time.deltaTime;
                spot = AgentMotion.OnNavMesh(target.position, _navSearchRadius, spot);
                _telegraph.MoveTo(spot);
                yield return null;
            }

            // 여기서부터 원이 멈춰 있어야 보고 빠져나갈 수 있다.
            yield return _telegraph.Fill(_fillTime);

            _agent.Warp(spot);
            SetBodyVisible(true);
            _motion.Follow(WolfAction.Emerge);
            _alreadyHit.Clear();
            HitArea.Circle(spot + Vector3.up * HitHeight, _radius, TargetMask, _damage, _alreadyHit);
            _telegraph.Hide();
            Gate.Release(this);
        }

        protected override void Cleanup()
        {
            _telegraph.Hide();
            // 가라앉은 채 끊기면 몸이 사라진 상태로 남는다.
            SetBodyVisible(true);
            _motion.Rest();
        }

        private void SetBodyVisible(bool visible)
        {
            foreach (Renderer body in _bodyRenderers) body.enabled = visible;
            foreach (Collider body in _bodyColliders) body.enabled = visible;
        }
    }
}
