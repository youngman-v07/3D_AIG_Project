using System;
using BossRaid.Common;
using UnityEngine;

namespace BossRaid.Boss
{
    // 포물선으로 날아가 정해 둔 지점에 떨어지며 범위 데미지를 준다. 예고 원은 던지는 쪽이 그린다.
    // 던질 때마다 생성·파괴하지 않도록 던지는 쪽이 풀로 돌려 쓴다(풀링 대상).
    public class ArcProjectile : MonoBehaviour
    {
        private const int MaxHitBuffer = 8;

        [SerializeField] private float _radius = 2.5f;
        [SerializeField] private int _damage = 20;
        [SerializeField] private float _arcHeight = 6f;
        // 날아가는 동안 굴러 보이게 하는 회전 속도(도/초).
        [SerializeField] private Vector3 _spin = new Vector3(360f, 120f, 0f);
        [SerializeField] private LayerMask _targetMask;

        private readonly Collider[] _hitBuffer = new Collider[MaxHitBuffer];
        private readonly IDamageable[] _damagedBuffer = new IDamageable[MaxHitBuffer];
        private Vector3 _from, _to;
        private float _flightTime, _elapsed;
        private Action<ArcProjectile> _onFinished;

        public float Radius => _radius;

        public void Launch(Vector3 from, Vector3 landPoint, float flightTime, Action<ArcProjectile> onFinished)
        {
            _from = from;
            _to = landPoint;
            _flightTime = Mathf.Max(flightTime, 0.01f);
            _elapsed = 0f;
            _onFinished = onFinished;
            transform.position = from;
            gameObject.SetActive(true);
        }

        private void Update()
        {
            _elapsed += Time.deltaTime;
            float u = Mathf.Clamp01(_elapsed / _flightTime);
            // 시작과 끝 높이가 달라도 정점이 _arcHeight만큼 위로 솟도록 직선 위에 4u(1-u) 곡선을 얹는다.
            Vector3 position = Vector3.Lerp(_from, _to, u) + Vector3.up * (4f * _arcHeight * u * (1f - u));
            transform.position = position;
            transform.Rotate(_spin * Time.deltaTime, Space.Self);

            if (u < 1f) return;

            ApplyDamage();
            gameObject.SetActive(false);
            _onFinished?.Invoke(this);
        }

        private void ApplyDamage()
        {
            int hitCount = Physics.OverlapSphereNonAlloc(
                _to, _radius, _hitBuffer, _targetMask, QueryTriggerInteraction.Ignore);

            // 한 대상에 콜라이더가 여러 개여도 한 번의 공격은 1회만 데미지를 준다.
            int damagedCount = 0;
            for (int i = 0; i < hitCount; i++)
            {
                IDamageable damageable = _hitBuffer[i].GetComponentInParent<IDamageable>();
                if (damageable == null || Contains(damageable, damagedCount)) continue;

                _damagedBuffer[damagedCount++] = damageable;
                damageable.TakeDamage(_damage, _hitBuffer[i].ClosestPoint(_to));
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
    }
}
