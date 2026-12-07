using System;
using BossRaid.Common;
using UnityEngine;

namespace BossRaid.Boss
{
    // 곧게 날아가는 초승달 검기. 플레이어나 벽에 닿으면 사라진다. 예고 띠는 쏘는 쪽이 그린다.
    // 쏠 때마다 생성·파괴하지 않도록 쏘는 쪽이 풀로 돌려 쓴다(풀링 대상).
    public class CrescentWave : MonoBehaviour
    {
        private const int MaxHits = 4;

        [SerializeField] private float _width = 3f;
        [SerializeField] private float _height = 1f;
        [SerializeField] private float _thickness = 0.5f;
        [SerializeField] private int _damage = 20;
        [SerializeField] private float _speed = 18f;
        [SerializeField] private float _maxDistance = 30f;
        // 판정 상자가 바닥(Arena 레이어)에 닿지 않도록 바닥에서 띄운 중심 높이.
        [SerializeField] private float _flightHeight = 1f;
        [SerializeField] private LayerMask _targetMask;
        [SerializeField] private LayerMask _wallMask;

        private readonly Collider[] _startHits = new Collider[MaxHits];
        private Vector3 _direction;
        private float _travelled;
        private float _length;
        private Action<CrescentWave> _onFinished;

        public float Width => _width;

        private Vector3 HalfExtents => new Vector3(_width * 0.5f, _height * 0.5f, _thickness * 0.5f);

        // 예고 띠 길이와 실제 비행 거리가 같도록 같은 상자로 벽까지의 거리를 잰다.
        public float MeasureLength(Vector3 groundOrigin, Vector3 direction)
        {
            Vector3 from = groundOrigin + Vector3.up * _flightHeight;
            return Physics.BoxCast(from, HalfExtents, direction, out RaycastHit hit, Quaternion.LookRotation(direction),
                _maxDistance, _wallMask, QueryTriggerInteraction.Ignore)
                ? hit.distance
                : _maxDistance;
        }

        public void Launch(Vector3 groundOrigin, Vector3 direction, Action<CrescentWave> onFinished)
        {
            _direction = direction.normalized;
            _length = MeasureLength(groundOrigin, _direction);
            _travelled = 0f;
            _onFinished = onFinished;
            transform.SetPositionAndRotation(groundOrigin + Vector3.up * _flightHeight, Quaternion.LookRotation(_direction));
            gameObject.SetActive(true);

            // BoxCast는 시작할 때 이미 겹쳐 있는 대상을 놓치므로, 코앞에서 쏜 경우는 따로 확인한다.
            int count = Physics.OverlapBoxNonAlloc(transform.position, HalfExtents, _startHits, transform.rotation,
                _targetMask, QueryTriggerInteraction.Ignore);
            if (count > 0) Hit(_startHits[0], _startHits[0].ClosestPoint(transform.position));
        }

        // 공격이 끊기거나 전투가 끝나 남은 검기를 치울 때 쓴다.
        public void Recall()
        {
            if (gameObject.activeSelf) Finish();
        }

        private void Update()
        {
            float step = Mathf.Min(_speed * Time.deltaTime, _length - _travelled);
            // 프레임 사이에 플레이어를 뚫고 지나가지 않도록 이번 프레임에 이동할 구간 전체를 훑는다.
            if (Physics.BoxCast(transform.position, HalfExtents, _direction, out RaycastHit hit, transform.rotation, step,
                    _targetMask, QueryTriggerInteraction.Ignore))
            {
                Hit(hit.collider, hit.point);
                return;
            }

            transform.position += _direction * step;
            _travelled += step;
            if (_travelled >= _length) Finish();
        }

        // 맞는 순간 사라지므로 한 발은 대상에게 최대 1회만 데미지를 준다.
        private void Hit(Collider target, Vector3 point)
        {
            IDamageable damageable = target.GetComponentInParent<IDamageable>();
            if (damageable != null) damageable.TakeDamage(_damage, point);
            Finish();
        }

        private void Finish()
        {
            gameObject.SetActive(false);
            _onFinished?.Invoke(this);
        }
    }
}
