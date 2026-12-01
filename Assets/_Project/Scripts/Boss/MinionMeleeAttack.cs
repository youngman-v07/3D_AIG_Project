using System.Collections;
using BossRaid.Common;
using UnityEngine;
using UnityEngine.AI;

namespace BossRaid.Boss
{
    // 앞쪽 작은 원을 예고한 뒤 몸통으로 들이받는다. 원이 꽉 차는 순간 원 안의 플레이어에게 데미지.
    [RequireComponent(typeof(NavMeshAgent))]
    public class MinionMeleeAttack : MinionAttack
    {
        private const int MaxHitBuffer = 4;

        [SerializeField] private float _attackRange = 2f;
        [SerializeField] private float _cooldown = 2f;
        [SerializeField] private float _telegraphTime = 0.6f;
        [SerializeField] private float _radius = 1.5f;
        // 원 중심을 몸 앞에 두어야 사거리(2m) 끝에 선 플레이어까지 덮는다.
        [SerializeField] private float _forwardOffset = 1f;
        [SerializeField] private int _damage = 10;
        [SerializeField] private float _lungeDistance = 1f;
        [SerializeField] private float _lungeTime = 0.12f;
        // 예고 동안 뒤로 젖혔다가 들이받으며 앞으로 숙이는 각도. 모델만 기울여 판정 위치는 그대로 둔다.
        [SerializeField] private float _windupTilt = -20f;
        [SerializeField] private float _strikeTilt = 25f;
        [SerializeField] private float _recoverTime = 0.3f;
        [SerializeField] private Transform _model;
        [SerializeField, Range(0f, 1f)] private float _outlineAlpha = 0.2f;
        [SerializeField, Range(0f, 1f)] private float _fillAlpha = 0.6f;
        [SerializeField] private Color _telegraphColor = Color.red;
        // 바닥과 겹쳐 깜빡이는 Z-fighting을 피하려고 살짝 띄운다.
        [SerializeField] private float _groundOffset = 0.02f;
        [SerializeField] private float _fillHeightOffset = 0.01f;
        [SerializeField] private LayerMask _targetMask;
        [SerializeField] private Renderer _telegraphRenderer;
        [SerializeField] private Renderer _fillRenderer;

        // 보스 예고와 같은 머티리얼(Sprites/Default)을 쓰므로 같은 색상 속성을 쓴다.
        private static readonly int ColorId = Shader.PropertyToID("_Color");

        private readonly Collider[] _hitBuffer = new Collider[MaxHitBuffer];
        private readonly IDamageable[] _damagedBuffer = new IDamageable[MaxHitBuffer];
        private MaterialPropertyBlock _block;
        private NavMeshAgent _agent;
        private Transform _outline, _fill;
        private Quaternion _modelRest;

        public override float AttackRange => _attackRange;
        public override float Cooldown => _cooldown;

        private void Awake()
        {
            _block = new MaterialPropertyBlock();
            _agent = GetComponent<NavMeshAgent>();
            _outline = _telegraphRenderer.transform;
            _fill = _fillRenderer.transform;
            _modelRest = _model.localRotation;
            SetTelegraphVisible(false);
        }

        public override IEnumerator Execute(Transform target)
        {
            // 예고 위치를 시작 순간에 고정해야 플레이어가 원을 보고 빠져나갈 수 있다.
            Vector3 center = transform.position + transform.forward * _forwardOffset;
            center.y = 0f;
            float diameter = _radius * 2f;

            PlaceDiscs(center);
            SetDiameter(_outline, diameter);
            SetDiameter(_fill, 0f);
            SetAlpha(_telegraphRenderer, _outlineAlpha);
            SetAlpha(_fillRenderer, _fillAlpha);
            SetTelegraphVisible(true);

            float elapsed = 0f;
            while (elapsed < _telegraphTime)
            {
                elapsed += Time.deltaTime;
                float u = Mathf.Clamp01(elapsed / _telegraphTime);
                // 미니언이 돌아서도 원은 처음 자리에 남아야 해서 매 프레임 다시 놓는다.
                PlaceDiscs(center);
                SetDiameter(_fill, Mathf.Lerp(0f, diameter, u));
                Tilt(Mathf.Lerp(0f, _windupTilt, u));
                yield return null;
            }

            SetTelegraphVisible(false);
            ApplyDamage(center);
            yield return Lunge();
        }

        public override void Cancel()
        {
            SetTelegraphVisible(false);
            Tilt(0f);
        }

        private IEnumerator Lunge()
        {
            float elapsed = 0f;
            while (elapsed < _lungeTime)
            {
                float step = Time.deltaTime;
                elapsed += step;
                _agent.Move(transform.forward * (_lungeDistance * step / _lungeTime));
                Tilt(Mathf.Lerp(_windupTilt, _strikeTilt, Mathf.Clamp01(elapsed / _lungeTime)));
                yield return null;
            }

            elapsed = 0f;
            while (elapsed < _recoverTime)
            {
                elapsed += Time.deltaTime;
                Tilt(Mathf.Lerp(_strikeTilt, 0f, Mathf.Clamp01(elapsed / _recoverTime)));
                yield return null;
            }
        }

        private void ApplyDamage(Vector3 center)
        {
            int hitCount = Physics.OverlapSphereNonAlloc(
                center, _radius, _hitBuffer, _targetMask, QueryTriggerInteraction.Ignore);

            // 한 대상에 콜라이더가 여러 개여도 한 번의 공격은 1회만 데미지를 준다.
            int damagedCount = 0;
            for (int i = 0; i < hitCount; i++)
            {
                IDamageable damageable = _hitBuffer[i].GetComponentInParent<IDamageable>();
                if (damageable == null || Contains(damageable, damagedCount)) continue;

                _damagedBuffer[damagedCount++] = damageable;
                damageable.TakeDamage(_damage, _hitBuffer[i].ClosestPoint(center));
            }
        }

        private bool Contains(IDamageable damageable, int count)
        {
            for (int i = 0; i < count; i++)
            {
                if (_damagedBuffer[i] == damageable) return true;
            }
            return false;
        }

        private void Tilt(float angle)
        {
            _model.localRotation = _modelRest * Quaternion.AngleAxis(angle, Vector3.right);
        }

        private void PlaceDiscs(Vector3 center)
        {
            Vector3 position = new Vector3(center.x, _groundOffset, center.z);
            _outline.position = position;
            _fill.position = position + Vector3.up * _fillHeightOffset;
        }

        private static void SetDiameter(Transform disc, float diameter)
        {
            disc.localScale = new Vector3(diameter, disc.localScale.y, diameter);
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
