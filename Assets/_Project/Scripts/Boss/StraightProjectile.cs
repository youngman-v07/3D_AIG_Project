using System;
using BossRaid.Common;
using UnityEngine;

namespace BossRaid.Boss
{
    // 곧게 날아가다 플레이어나 벽에 닿으면 사라진다. 예고 띠는 쏘는 쪽이 그린다.
    // 쏠 때마다 생성·파괴하지 않도록 쏘는 쪽이 풀로 돌려 쓴다(풀링 대상).
    public class StraightProjectile : MonoBehaviour
    {
        [SerializeField] private float _radius = 0.3f;
        [SerializeField] private int _damage = 8;
        [SerializeField] private float _speed = 14f;
        // 아무것도 맞히지 못해도 이 거리를 넘으면 풀로 돌아간다.
        [SerializeField] private float _maxDistance = 20f;
        [SerializeField] private LayerMask _targetMask;
        [SerializeField] private LayerMask _wallMask;

        private Vector3 _direction;
        private float _travelled;
        private Action<StraightProjectile> _onFinished;

        public float Radius => _radius;

        public void Launch(Vector3 from, Vector3 direction, Action<StraightProjectile> onFinished)
        {
            _direction = direction.normalized;
            _travelled = 0f;
            _onFinished = onFinished;
            transform.SetPositionAndRotation(from, Quaternion.LookRotation(_direction));
            gameObject.SetActive(true);
        }

        private void Update()
        {
            float step = _speed * Time.deltaTime;
            // 프레임 사이에 플레이어를 뚫고 지나가지 않도록 이번 프레임에 이동할 구간 전체를 훑는다.
            if (Physics.SphereCast(transform.position, _radius, _direction, out RaycastHit hit, step,
                    _targetMask | _wallMask, QueryTriggerInteraction.Ignore))
            {
                // 벽과 플레이어 중 먼저 닿은 쪽에서 멈추므로 한 발은 대상에게 최대 1회만 데미지를 준다.
                if (IsInMask(hit.collider.gameObject.layer, _targetMask))
                {
                    IDamageable damageable = hit.collider.GetComponentInParent<IDamageable>();
                    if (damageable != null) damageable.TakeDamage(_damage, hit.point);
                }
                Finish();
                return;
            }

            transform.position += _direction * step;
            _travelled += step;
            if (_travelled >= _maxDistance) Finish();
        }

        private void Finish()
        {
            gameObject.SetActive(false);
            _onFinished?.Invoke(this);
        }

        private static bool IsInMask(int layer, LayerMask mask)
        {
            return (mask.value & (1 << layer)) != 0;
        }
    }
}
