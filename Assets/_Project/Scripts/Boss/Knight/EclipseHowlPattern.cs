using System.Collections;
using System.Collections.Generic;
using BossRaid.Common;
using UnityEngine;
using UnityEngine.AI;

namespace BossRaid.Boss
{
    // 검은 늑대: 중앙에서 포효하면 검은 검들이 떨어지고, 이어서 충격파 링이 퍼진다. 링은 구르기 무적으로 통과한다.
    [RequireComponent(typeof(NavMeshAgent))]
    public class EclipseHowlPattern : GatedPattern
    {
        private const int MaxHits = 4;
        private const float HitHeight = 1f;
        private const float FullAngle = 360f;

        [SerializeField] private float _cooldown = 25f;
        [SerializeField] private Vector3 _arenaCenter = Vector3.zero;
        [SerializeField] private float _leapTime = 0.8f;
        [SerializeField] private float _leapHeight = 6f;
        [SerializeField] private float _navSearchRadius = 4f;

        [Header("검 낙하")]
        [SerializeField, Min(1)] private int _swordCount = 8;
        [SerializeField] private float _swordRadius = 2.5f;
        [SerializeField] private float _swordTelegraphTime = 1.2f;
        [SerializeField] private int _swordDamage = 20;
        [SerializeField] private float _spreadMin = 3f;
        [SerializeField] private float _spreadMax = 14f;
        // 예고 시간의 마지막 이 비율 동안 검이 떨어져, 원이 꽉 차는 순간 바닥에 닿는다.
        [SerializeField, Range(0.05f, 1f)] private float _fallPortion = 0.35f;
        [SerializeField] private float _dropHeight = 14f;
        [SerializeField] private GroundTelegraph _telegraphPrefab;
        [SerializeField] private Transform _swordPrefab;

        [Header("충격파 링")]
        [SerializeField] private float _ringDelay = 0.7f;
        [SerializeField] private float _ringSpeed = 15f;
        // 이 폭을 지나는 시간이 구르기 무적 0.3초보다 짧아야 통과할 수 있다.
        [SerializeField] private float _ringWidth = 1.5f;
        [SerializeField] private float _ringMaxRadius = 65f;
        [SerializeField] private int _ringDamage = 25;
        [SerializeField] private GroundTelegraph _ring;

        private readonly HashSet<IDamageable> _alreadyHit = new HashSet<IDamageable>();
        private readonly Collider[] _ringHits = new Collider[MaxHits];
        private GroundTelegraph[] _telegraphs;
        private Transform[] _swords;
        private Vector3[] _spots;
        private NavMeshAgent _agent;
        private WolfMotion _motion;
        private float _restOffset;
        private float _readyTime;

        public override bool IsAvailable => Time.time >= _readyTime;

        private void Awake()
        {
            _agent = GetComponent<NavMeshAgent>();
            _motion = GetComponent<WolfMotion>();
            _restOffset = _agent.baseOffset;
            // 검과 원은 한 번 만들어 두고 다시 쓴다(풀링).
            _telegraphs = new GroundTelegraph[_swordCount];
            _swords = new Transform[_swordCount];
            _spots = new Vector3[_swordCount];
            for (int i = 0; i < _swordCount; i++)
            {
                _telegraphs[i] = Instantiate(_telegraphPrefab);
                _swords[i] = Instantiate(_swordPrefab);
                _swords[i].gameObject.SetActive(false);
            }
        }

        public override IEnumerator Execute(Transform target)
        {
            yield return Gate.Acquire(this);
            _readyTime = Time.time + _cooldown;

            Vector3 center = AgentMotion.OnNavMesh(_arenaCenter, _navSearchRadius, GroundPosition);
            _motion.Windup(WolfAction.Leap, 0, _leapTime);
            yield return AgentMotion.Leap(_agent, center, _leapTime, _leapHeight, _restOffset);
            FaceFlat(target.position);

            // 검이 바닥에 닿는 순간에 포효 자세가 오게 한다.
            _motion.Windup(WolfAction.Howl, 0, _swordTelegraphTime);
            yield return DropSwords(target);
            _motion.Strike();
            yield return new WaitForSeconds(_ringDelay);
            HideSwords();
            yield return SpreadRing(center);

            Gate.Release(this);
            _readyTime = Time.time + _cooldown;
        }

        protected override void Cleanup()
        {
            foreach (GroundTelegraph telegraph in _telegraphs) telegraph.Hide();
            HideSwords();
            _ring.Hide();
            _agent.baseOffset = _restOffset;
            _motion.Rest();
        }

        private IEnumerator DropSwords(Transform target)
        {
            // 하나는 플레이어가 선 자리에 떨어져야 가만히 있을 수 없다.
            _spots[0] = AgentMotion.OnNavMesh(target.position, _navSearchRadius, GroundPosition);
            for (int i = 1; i < _swordCount; i++)
            {
                Vector3 offset = Quaternion.Euler(0f, Random.Range(0f, FullAngle), 0f) * Vector3.forward
                    * Random.Range(_spreadMin, _spreadMax);
                _spots[i] = AgentMotion.OnNavMesh(_spots[0] + offset, _navSearchRadius, _spots[0]);
            }
            for (int i = 0; i < _swordCount; i++) _telegraphs[i].ShowCircle(_spots[i], _swordRadius);

            float elapsed = 0f;
            while (elapsed < _swordTelegraphTime)
            {
                elapsed += Time.deltaTime;
                float t = Mathf.Clamp01(elapsed / _swordTelegraphTime);
                float fall = Mathf.InverseLerp(1f - _fallPortion, 1f, t);
                for (int i = 0; i < _swordCount; i++)
                {
                    _telegraphs[i].SetFill(t);
                    if (fall <= 0f) continue;

                    _swords[i].position = _spots[i] + Vector3.up * (_dropHeight * (1f - fall * fall));
                    _swords[i].gameObject.SetActive(true);
                }
                yield return null;
            }

            // 원이 겹쳐도 한 번의 공격이므로 대상 기록을 함께 쓴다.
            _alreadyHit.Clear();
            for (int i = 0; i < _swordCount; i++)
            {
                _swords[i].position = _spots[i];
                HitArea.Circle(_spots[i] + Vector3.up * HitHeight, _swordRadius, TargetMask, _swordDamage, _alreadyHit);
                _telegraphs[i].Hide();
            }
        }

        private IEnumerator SpreadRing(Vector3 center)
        {
            _alreadyHit.Clear();
            float radius = 0f;
            while (radius < _ringMaxRadius)
            {
                radius += _ringSpeed * Time.deltaTime;
                _ring.ShowRing(center, radius, _ringWidth);
                HitRing(center, radius);
                yield return null;
            }
            _ring.Hide();
        }

        private void HitRing(Vector3 center, float radius)
        {
            float inner = radius - _ringWidth * 0.5f;
            float outer = radius + _ringWidth * 0.5f;
            int count = Physics.OverlapSphereNonAlloc(center + Vector3.up * HitHeight, outer, _ringHits, TargetMask,
                QueryTriggerInteraction.Ignore);

            for (int i = 0; i < count; i++)
            {
                Bounds bounds = _ringHits[i].bounds;
                Vector3 offset = bounds.center - center;
                offset.y = 0f;
                // 링이 완전히 지나간 안쪽 대상은 맞지 않는다.
                if (offset.magnitude + bounds.extents.x < inner) continue;

                IDamageable damageable = _ringHits[i].GetComponentInParent<IDamageable>();
                if (damageable == null || _alreadyHit.Contains(damageable)) continue;
                // 구르기 무적 중에 닿은 것은 맞은 것으로 기록하지 않는다. 링 안에서 무적이 끝나면 맞아야 한다.
                if (damageable is Health health && health.IsInvincible) continue;

                _alreadyHit.Add(damageable);
                damageable.TakeDamage(_ringDamage, _ringHits[i].ClosestPoint(center));
            }
        }

        private void HideSwords()
        {
            foreach (Transform sword in _swords) sword.gameObject.SetActive(false);
        }
    }
}
