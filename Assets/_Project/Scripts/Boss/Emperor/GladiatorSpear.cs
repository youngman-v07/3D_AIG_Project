using System.Collections;
using System.Collections.Generic;
using BossRaid.Common;
using UnityEngine;

namespace BossRaid.Boss
{
    // 직선 띠를 예고한 뒤 띠가 꽉 차는 순간 같은 범위를 찌른다.
    public class GladiatorSpear : MinionAttack
    {
        private const int MaxHits = 8;
        private const float MinFacingSqrDistance = 0.0001f;
        private const float Half = 0.5f;

        [SerializeField] private float _attackRange = 5f;
        [SerializeField] private float _cooldown = 2.5f;
        [SerializeField] private float _telegraphTime = 0.7f;
        [SerializeField] private float _width = 1f;
        [SerializeField] private float _length = 5f;
        [SerializeField] private float _hitHeight = 2f;
        [SerializeField] private int _damage = 12;
        [SerializeField] private float _recoverTime = 0.4f;
        [SerializeField] private LayerMask _targetMask;
        [SerializeField] private GroundTelegraph _telegraph;

        private readonly Collider[] _buffer = new Collider[MaxHits];
        private readonly HashSet<IDamageable> _hit = new HashSet<IDamageable>();

        public override float AttackRange => _attackRange;
        public override float Cooldown => _cooldown;

        public override IEnumerator Execute(Transform target)
        {
            // 방향을 예고 시작 순간에 고정해야 플레이어가 띠를 보고 옆으로 빠질 수 있다.
            Vector3 direction = target.position - transform.position;
            direction.y = 0f;
            if (direction.sqrMagnitude < MinFacingSqrDistance) direction = transform.forward;
            direction.Normalize();
            transform.rotation = Quaternion.LookRotation(direction);
            Vector3 origin = transform.position;

            _telegraph.ShowStrip(origin, direction, _width, _length);
            yield return _telegraph.Fill(_telegraphTime);
            _telegraph.Hide();

            Thrust(origin, direction);
            yield return new WaitForSeconds(_recoverTime);
        }

        public override void Cancel()
        {
            _telegraph.Hide();
        }

        // HitArea에 직사각형 판정이 없어 상자로 직접 겹침을 본다. 띠와 같은 폭·길이라 예고와 판정이 어긋나지 않는다.
        private void Thrust(Vector3 origin, Vector3 direction)
        {
            Quaternion rotation = Quaternion.LookRotation(direction);
            Vector3 center = origin + direction * (_length * Half);
            Vector3 halfExtents = new Vector3(_width * Half, _hitHeight * Half, _length * Half);
            int count = Physics.OverlapBoxNonAlloc(center, halfExtents, _buffer, rotation, _targetMask, QueryTriggerInteraction.Ignore);

            _hit.Clear();
            for (int i = 0; i < count; i++)
            {
                IDamageable damageable = _buffer[i].GetComponentInParent<IDamageable>();
                if (damageable == null || !_hit.Add(damageable)) continue;

                damageable.TakeDamage(_damage, _buffer[i].ClosestPoint(origin));
            }
        }
    }
}
