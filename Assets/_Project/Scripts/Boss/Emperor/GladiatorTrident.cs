using System.Collections;
using System.Collections.Generic;
using BossRaid.Common;
using UnityEngine;

namespace BossRaid.Boss
{
    // 짧은 직선 띠를 예고하고 찌르기를 연달아 세 번 한다. 찌를 때마다 플레이어 쪽으로 다시 겨눈다.
    public class GladiatorTrident : MinionAttack
    {
        private const int MaxHits = 8;
        private const float MinFacingSqrDistance = 0.0001f;
        private const float Half = 0.5f;

        [SerializeField] private float _attackRange = 3.5f;
        [SerializeField] private float _cooldown = 3f;
        [SerializeField, Min(1)] private int _thrustCount = 3;
        [SerializeField] private float _telegraphTime = 0.45f;
        // 찌르기 시작 간격(예고 + 이 값)이 플레이어 피격 무적 0.6초보다 길어야 2~3타째가 무적에 먹히지 않는다.
        [SerializeField] private float _betweenThrustsTime = 0.25f;
        [SerializeField] private float _width = 1.2f;
        [SerializeField] private float _length = 3.5f;
        [SerializeField] private float _hitHeight = 2f;
        [SerializeField] private int _damage = 6;
        [SerializeField] private float _recoverTime = 0.5f;
        [SerializeField] private LayerMask _targetMask;
        [SerializeField] private GroundTelegraph _telegraph;

        private readonly Collider[] _buffer = new Collider[MaxHits];
        private readonly HashSet<IDamageable> _hit = new HashSet<IDamageable>();

        public override float AttackRange => _attackRange;
        public override float Cooldown => _cooldown;

        public override IEnumerator Execute(Transform target)
        {
            for (int i = 0; i < _thrustCount; i++)
            {
                // 방향을 찌를 때마다 예고 시작 순간에 고정해야 매번 띠를 보고 피할 수 있다.
                Vector3 direction = target.position - transform.position;
                direction.y = 0f;
                if (direction.sqrMagnitude < MinFacingSqrDistance) direction = transform.forward;
                direction.Normalize();
                transform.rotation = Quaternion.LookRotation(direction);
                Vector3 origin = transform.position;

                _telegraph.ShowStrip(origin, direction, _width, _length);
                yield return _telegraph.Fill(_telegraphTime);
                _telegraph.Hide();

                // 찌르기마다 별개의 공격이므로 대상당 1회 기록을 새로 시작한다.
                Thrust(origin, direction);
                yield return new WaitForSeconds(_betweenThrustsTime);
            }
            yield return new WaitForSeconds(_recoverTime);
        }

        public override void Cancel()
        {
            _telegraph.Hide();
        }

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
