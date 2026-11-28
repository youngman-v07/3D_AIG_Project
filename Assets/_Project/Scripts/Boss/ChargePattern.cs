using System.Collections;
using BossRaid.Common;
using UnityEngine;
using UnityEngine.AI;

namespace BossRaid.Boss
{
    [RequireComponent(typeof(NavMeshAgent))]
    public class ChargePattern : BossPattern
    {
        private const int MaxHitBuffer = 8;
        private const float MinFacingSqrDistance = 0.0001f;

        [SerializeField] private float _maxDistance = 15f;
        [SerializeField] private float _chargeSpeed = 20f;
        // 돌진 중 피격 판정 반경. 예고 띠의 폭도 이 값의 두 배로 맞춰 보이는 범위와 판정을 일치시킨다.
        [SerializeField] private float _hitRadius = 1.5f;
        [SerializeField] private int _damage = 30;
        [SerializeField] private float _wallRecoverTime = 2.5f;
        [SerializeField] private float _telegraphTime = 0.8f;
        [SerializeField, Range(0f, 1f)] private float _outlineAlpha = 0.2f;
        [SerializeField, Range(0f, 1f)] private float _fillAlpha = 0.6f;
        [SerializeField] private Color _telegraphColor = Color.red;
        // 바닥과 겹쳐 깜빡이는 Z-fighting을 피하려고 살짝 띄운다.
        [SerializeField] private float _groundOffset = 0.02f;
        // 채움 띠가 범위 띠와 같은 높이면 서로 Z-fighting이 나서 조금 더 띄운다.
        [SerializeField] private float _fillHeightOffset = 0.01f;
        [SerializeField] private LayerMask _targetMask;
        [SerializeField] private Renderer _telegraphRenderer;
        [SerializeField] private Renderer _fillRenderer;

        // 다른 패턴과 같은 머티리얼(Sprites/Default)을 쓰므로 같은 색상 속성을 쓴다.
        private static readonly int ColorId = Shader.PropertyToID("_Color");

        private readonly Collider[] _hitBuffer = new Collider[MaxHitBuffer];
        private readonly IDamageable[] _damagedBuffer = new IDamageable[MaxHitBuffer];
        private MaterialPropertyBlock _block;
        private NavMeshAgent _agent;
        private BossMotion _motion;
        private Transform _telegraphTransform;
        private Transform _fillTransform;
        private bool _hitWall;
        private int _damagedCount;

        // BossController는 Execute가 끝난 뒤 이 값을 읽으므로, 방금 돌진의 결과가 반영된다.
        public override float RecoverTime => _hitWall ? _wallRecoverTime : base.RecoverTime;

        private void Awake()
        {
            _block = new MaterialPropertyBlock();
            _agent = GetComponent<NavMeshAgent>();
            _motion = GetComponent<BossMotion>();
            _telegraphTransform = _telegraphRenderer.transform;
            _fillTransform = _fillRenderer.transform;
            SetTelegraphVisible(false);
        }

        public override IEnumerator Execute(Transform target)
        {
            FaceTarget(target);
            Vector3 direction = transform.forward;
            direction.y = 0f;
            direction.Normalize();

            // 예고 띠 길이가 실제 돌진 거리와 같아야 플레이어가 피할 위치를 읽을 수 있어서 경로를 먼저 정한다.
            float distance = MeasureChargeDistance(direction);
            // 벽 충돌 여부를 미리 알기 때문에, 처음부터 벽에 부딪혀 튕기는 모션과 일반 모션 중 하나를 고른다.
            _motion.Play(_hitWall ? MotionClipId.ChargeWall : MotionClipId.Charge, _telegraphTime);
            yield return ShowTelegraph(direction, distance);
            yield return Charge(direction, distance);

            SetTelegraphVisible(false);
        }

        public override void Cancel()
        {
            SetTelegraphVisible(false);
            _motion.Stop();
        }

        // 예고 방향을 시작 시점에 고정해야 플레이어가 보고 피할 수 있다.
        private void FaceTarget(Transform target)
        {
            Vector3 toTarget = target.position - transform.position;
            toTarget.y = 0f;
            if (toTarget.sqrMagnitude < MinFacingSqrDistance) return;

            transform.rotation = Quaternion.LookRotation(toTarget);
        }

        private float MeasureChargeDistance(Vector3 direction)
        {
            // transform은 baseOffset만큼 떠 있어서, NavMesh 위의 위치에서 경로를 잰다.
            Vector3 start = _agent.nextPosition;
            Vector3 end = start + direction * _maxDistance;

            // 아레나의 NavMesh 가장자리가 곧 벽 앞이라, 경로가 막히면 벽에 부딪히는 돌진으로 본다.
            _hitWall = NavMesh.Raycast(start, end, out NavMeshHit hit, NavMesh.AllAreas);
            if (!_hitWall) return _maxDistance;

            Vector3 flat = hit.position - start;
            flat.y = 0f;
            return flat.magnitude;
        }

        private IEnumerator ShowTelegraph(Vector3 direction, float distance)
        {
            Quaternion rotation = Quaternion.LookRotation(direction);
            Vector3 origin = new Vector3(transform.position.x, _groundOffset, transform.position.z);
            Vector3 fillOrigin = origin + Vector3.up * _fillHeightOffset;

            PlaceStrip(_telegraphTransform, origin, rotation, distance);
            PlaceStrip(_fillTransform, fillOrigin, rotation, 0f);
            SetAlpha(_telegraphRenderer, _outlineAlpha);
            SetAlpha(_fillRenderer, _fillAlpha);
            SetTelegraphVisible(true);

            float elapsed = 0f;
            while (elapsed < _telegraphTime)
            {
                elapsed += Time.deltaTime;
                // 채움이 끝까지 닿는 순간 돌진하므로, 남은 시간을 그대로 보여 주도록 선형으로 늘린다.
                PlaceStrip(_fillTransform, fillOrigin, rotation, Mathf.Lerp(0f, distance, elapsed / _telegraphTime));
                yield return null;
            }
        }

        // 스케일은 중심 기준으로 늘어나므로, 보스 쪽 끝을 고정하려고 길이의 절반만큼 앞으로 옮긴다.
        private void PlaceStrip(Transform strip, Vector3 origin, Quaternion rotation, float length)
        {
            strip.SetPositionAndRotation(origin + rotation * Vector3.forward * (length * 0.5f), rotation);
            strip.localScale = new Vector3(_hitRadius * 2f, strip.localScale.y, length);
        }

        private IEnumerator Charge(Vector3 direction, float distance)
        {
            // 한 번의 돌진은 대상당 1회만 데미지를 주므로 프레임이 바뀌어도 기록을 유지한다.
            _damagedCount = 0;
            float travelled = 0f;
            while (travelled < distance)
            {
                float step = Mathf.Min(_chargeSpeed * Time.deltaTime, distance - travelled);
                _agent.Move(direction * step);
                travelled += step;
                ApplyDamage();
                yield return null;
            }
        }

        private void ApplyDamage()
        {
            Vector3 origin = transform.position;
            int hitCount = Physics.OverlapSphereNonAlloc(
                origin, _hitRadius, _hitBuffer, _targetMask, QueryTriggerInteraction.Ignore);

            for (int i = 0; i < hitCount; i++)
            {
                IDamageable damageable = _hitBuffer[i].GetComponentInParent<IDamageable>();
                if (damageable == null || Contains(damageable)) continue;

                _damagedBuffer[_damagedCount++] = damageable;
                damageable.TakeDamage(_damage, _hitBuffer[i].ClosestPoint(origin));
            }
        }

        private bool Contains(IDamageable damageable)
        {
            for (int i = 0; i < _damagedCount; i++)
            {
                if (_damagedBuffer[i] == damageable) return true;
            }
            return false;
        }

        private void SetTelegraphVisible(bool visible)
        {
            _telegraphRenderer.enabled = visible;
            _fillRenderer.enabled = visible;
        }

        private void SetAlpha(Renderer target, float alpha)
        {
            Color color = _telegraphColor;
            color.a = alpha;
            target.GetPropertyBlock(_block);
            _block.SetColor(ColorId, color);
            target.SetPropertyBlock(_block);
        }
    }
}
