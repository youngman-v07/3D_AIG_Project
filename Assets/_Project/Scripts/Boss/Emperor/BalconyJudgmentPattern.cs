using System.Collections;
using BossRaid.Common;
using UnityEngine;
using UnityEngine.AI;
using UnityEngine.Events;

namespace BossRaid.Boss
{
    // HP 75%·45%에서 EmperorPhase가 부르는 발코니 심판. 황제석으로 사라져 4구역 심판을 내린 뒤 지친 채 내려와 그로기에 든다.
    // BossPattern이 아닌 이유: 거리·재사용 대기로 고르는 일반 패턴이 아니라 체력 경계에서만 불리기 때문이다.
    [RequireComponent(typeof(Health))]
    [RequireComponent(typeof(BossController))]
    [RequireComponent(typeof(NavMeshAgent))]
    public class BalconyJudgmentPattern : MonoBehaviour
    {
        private const int RingAngleCount = 24;
        private const float FullAngle = 360f;
        // 정확히 최소 거리에 놓으면 부동소수 오차로 4m 미만이 되므로 살짝 바깥에서 찾는다.
        private const float RingMargin = 1.05f;

        [SerializeField] private SectorJudgment _judgment;
        [SerializeField] private Transform _boxSeat;
        [SerializeField] private Transform _boxJump;
        [SerializeField] private Transform _arenaCenter;

        [Header("4구역 심판")]
        [SerializeField, Min(1)] private int _sectorCount = 4;
        [SerializeField, Min(0)] private int _safeCount = 1;
        [SerializeField, Min(0f)] private float _telegraphTime = 2f;
        [SerializeField] private int _damage = 30;
        [SerializeField] private float _judgmentRadius = 45f;
        [SerializeField] private bool _spears = true;
        [SerializeField] private bool _lightning = true;

        [Header("지친 등장")]
        [SerializeField, Min(0f)] private float _entranceWarning = 0.5f;
        [SerializeField, Min(0f)] private float _jumpTime = 0.6f;
        [SerializeField, Min(0f)] private float _jumpHeight = 6f;
        [SerializeField, Min(0f)] private float _minPlayerDistance = 4f;
        // 아레나 경계 안쪽으로 보는 반지름. 벽에 걸친 자리에 등장하지 않게 벽보다 조금 작게 둔다.
        [SerializeField, Min(0f)] private float _arenaRadius = 40f;
        [SerializeField, Min(0f)] private float _ringStep = 2f;
        [SerializeField, Min(0f)] private float _clearRadius = 1.5f;
        [SerializeField] private float _clearHeight = 1f;
        [SerializeField] private LayerMask _blockMask;
        [SerializeField, Min(0.1f)] private float _navSearchRadius = 3f;
        [SerializeField] private GroundTelegraph _entranceTelegraph;
        [SerializeField, Min(0f)] private float _entranceMarkRadius = 2f;

        [Header("그로기")]
        [SerializeField, Min(0f)] private float _groggyTime = 6f;

        // 연출은 에셋이 정해진 뒤 씬에서 연결한다. 사라질 때는 황금빛 이펙트와 모델 숨김, 내려올 때는 모델 표시를 건다.
        [Header("연출 훅")]
        [SerializeField] private UnityEvent _onVanish;
        [SerializeField] private UnityEvent _onAppear;
        [SerializeField] private UnityEvent _onGroggyStart;
        [SerializeField] private UnityEvent _onGroggyEnd;

        private Health _health;
        private BossController _controller;
        private NavMeshAgent _agent;
        private int[] _lastSafeSectors;
        private bool _performing;

        private void Awake()
        {
            _health = GetComponent<Health>();
            _controller = GetComponent<BossController>();
            _agent = GetComponent<NavMeshAgent>();
        }

        public IEnumerator Perform(Transform target)
        {
            if (_judgment == null || _arenaCenter == null) yield break;

            _performing = true;
            _health.SetInvincible(true);
            _controller.Hold();
            while (!_controller.IsHolding) yield return null;

            _onVanish.Invoke();
            _agent.enabled = false;
            if (_boxSeat != null) transform.SetPositionAndRotation(_boxSeat.position, _boxSeat.rotation);

            yield return _judgment.Run(_sectorCount, _safeCount, _telegraphTime, _damage, _arenaCenter, _judgmentRadius,
                _spears, _lightning, null, _lastSafeSectors);
            _lastSafeSectors = CopyOf(_judgment.LastSafeSectors);

            Vector3 landing = PickEntrance(target);
            if (_entranceTelegraph != null)
            {
                _entranceTelegraph.ShowCircle(landing, _entranceMarkRadius);
                yield return _entranceTelegraph.Fill(_entranceWarning);
                _entranceTelegraph.Hide();
            }
            else
            {
                yield return new WaitForSeconds(_entranceWarning);
            }

            _onAppear.Invoke();
            yield return Jump(landing);
            RestoreAgent(landing);

            // 그로기는 빈틈이라 무적을 풀고, 이동·공격은 Hold로 막아 둔다.
            _health.SetInvincible(false);
            _onGroggyStart.Invoke();
            yield return new WaitForSeconds(_groggyTime);
            _onGroggyEnd.Invoke();

            _performing = false;
            _controller.Resume();
        }

        // 플레이어 사망·보스 사망으로 Perform이 끊겼을 때 무적과 비활성 에이전트를 되돌린다.
        public void Cancel()
        {
            if (_judgment != null) _judgment.Cancel();
            if (_entranceTelegraph != null) _entranceTelegraph.Hide();
            if (!_performing) return;

            _performing = false;
            _health.SetInvincible(false);
            // 죽은 뒤에도 BossController가 에이전트를 멈추려 하므로 비활성인 채로 두지 않는다.
            RestoreAgent(transform.position);
            _onGroggyEnd.Invoke();
        }

        private IEnumerator Jump(Vector3 landing)
        {
            Vector3 start = _boxJump != null ? _boxJump.position : landing;
            float elapsed = 0f;
            while (elapsed < _jumpTime)
            {
                elapsed += Time.deltaTime;
                float t = _jumpTime > 0f ? Mathf.Clamp01(elapsed / _jumpTime) : 1f;
                Vector3 position = Vector3.Lerp(start, landing, t);
                // 포물선: t=0.5에서 최대 높이가 되도록 4t(1-t)를 쓴다.
                position.y += _jumpHeight * 4f * t * (1f - t);
                transform.position = position;
                yield return null;
            }
            transform.position = landing;
        }

        private void RestoreAgent(Vector3 position)
        {
            if (NavMesh.SamplePosition(position, out NavMeshHit hit, _navSearchRadius, NavMesh.AllAreas)) position = hit.position;
            transform.position = position;
            _agent.enabled = true;
            if (_agent.isOnNavMesh) _agent.Warp(position);
        }

        // 아레나 중앙을 우선하되, 플레이어와 너무 가깝거나 막힌 자리라면 플레이어에서 최소 거리만큼 떨어진 고리 위에서 중앙에 가장 가까운 자리를 고른다.
        private Vector3 PickEntrance(Transform target)
        {
            Vector3 center = _arenaCenter.position;
            if (target == null) return TryValid(center, null, out Vector3 free) ? free : center;
            if (TryValid(center, target, out Vector3 centerSpot)) return centerSpot;

            bool found = false;
            Vector3 best = center;
            float bestDistance = float.MaxValue;
            float maxRadius = _arenaRadius * 2f;
            for (float radius = _minPlayerDistance * RingMargin; radius <= maxRadius; radius += Mathf.Max(_ringStep, 0.5f))
            {
                for (int i = 0; i < RingAngleCount; i++)
                {
                    Vector3 offset = Quaternion.Euler(0f, FullAngle * i / RingAngleCount, 0f) * Vector3.forward * radius;
                    if (!TryValid(target.position + offset, target, out Vector3 spot)) continue;

                    float distance = FlatDistance(spot, center);
                    if (distance < bestDistance)
                    {
                        bestDistance = distance;
                        best = spot;
                        found = true;
                    }
                }
                // 안쪽 고리에서 찾았다면 더 바깥 고리는 중앙에서 더 멀 수밖에 없어 이미 가장 가까운 자리다.
                if (found) break;
            }
            return best;
        }

        private bool TryValid(Vector3 point, Transform target, out Vector3 spot)
        {
            spot = point;
            if (FlatDistance(point, _arenaCenter.position) > _arenaRadius) return false;
            if (NavMesh.SamplePosition(point, out NavMeshHit hit, _navSearchRadius, NavMesh.AllAreas)) spot = hit.position;
            else return false;

            if (FlatDistance(spot, _arenaCenter.position) > _arenaRadius) return false;
            if (target != null && FlatDistance(spot, target.position) < _minPlayerDistance) return false;
            return _blockMask.value == 0 || !Physics.CheckSphere(spot + Vector3.up * _clearHeight, _clearRadius, _blockMask);
        }

        private static float FlatDistance(Vector3 a, Vector3 b)
        {
            a.y = 0f;
            b.y = 0f;
            return Vector3.Distance(a, b);
        }

        private static int[] CopyOf(System.Collections.Generic.IReadOnlyList<int> source)
        {
            int[] copy = new int[source.Count];
            for (int i = 0; i < copy.Length; i++) copy[i] = source[i];
            return copy;
        }
    }
}
