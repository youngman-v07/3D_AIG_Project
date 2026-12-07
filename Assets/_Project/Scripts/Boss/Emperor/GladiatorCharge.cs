using System.Collections;
using System.Collections.Generic;
using BossRaid.Common;
using UnityEngine;
using UnityEngine.AI;

namespace BossRaid.Boss
{
    // 직선 띠를 예고한 뒤 돌진하고, 도착하면 짧은 부채꼴로 베는 1라운드 검투사 공격.
    // ChargePattern은 BossPattern이라 MinionController가 못 쓰므로 MinionAttack으로 따로 만든다.
    [RequireComponent(typeof(NavMeshAgent))]
    public class GladiatorCharge : MinionAttack
    {
        private const float MinFacingSqrDistance = 0.0001f;

        [SerializeField] private float _attackRange = 9f;
        [SerializeField] private float _cooldown = 3f;
        [SerializeField] private float _telegraphTime = 0.8f;
        [SerializeField] private float _chargeDistance = 7f;
        [SerializeField] private float _chargeTime = 0.35f;
        [SerializeField] private float _chargeWidth = 1.6f;
        [SerializeField] private int _chargeDamage = 12;
        // 돌진 직후 베기까지의 짧은 예고. 없으면 돌진에 맞고 곧바로 베기가 겹쳐 피할 수 없다.
        [SerializeField] private float _slashTelegraphTime = 0.3f;
        [SerializeField] private float _slashRadius = 2.5f;
        [SerializeField] private float _slashAngle = 120f;
        [SerializeField] private int _slashDamage = 10;
        [SerializeField] private float _recoverTime = 0.4f;
        [SerializeField] private LayerMask _targetMask;
        [SerializeField] private GroundTelegraph _telegraph;

        private readonly HashSet<IDamageable> _hit = new HashSet<IDamageable>();
        private NavMeshAgent _agent;

        public override float AttackRange => _attackRange;
        public override float Cooldown => _cooldown;

        private void Awake()
        {
            _agent = GetComponent<NavMeshAgent>();
        }

        public override IEnumerator Execute(Transform target)
        {
            // 방향을 예고 시작 순간에 고정해야 플레이어가 띠를 보고 빠질 수 있다.
            Vector3 direction = target.position - transform.position;
            direction.y = 0f;
            if (direction.sqrMagnitude < MinFacingSqrDistance) direction = transform.forward;
            direction.Normalize();
            transform.rotation = Quaternion.LookRotation(direction);

            _telegraph.ShowStrip(transform.position, direction, _chargeWidth, _chargeDistance);
            yield return _telegraph.Fill(_telegraphTime);
            _telegraph.Hide();

            yield return Charge(direction);

            _telegraph.ShowSector(transform.position, transform.eulerAngles.y, _slashRadius, _slashAngle);
            yield return _telegraph.Fill(_slashTelegraphTime);
            _telegraph.Hide();

            _hit.Clear();
            HitArea.Sector(transform.position, transform.forward, _slashRadius, _slashAngle, _targetMask, _slashDamage, _hit);
            yield return new WaitForSeconds(_recoverTime);
        }

        public override void Cancel()
        {
            _telegraph.Hide();
        }

        private IEnumerator Charge(Vector3 direction)
        {
            // 돌진 한 번에 대상당 1회만 맞도록 집합을 돌진 내내 유지한다.
            _hit.Clear();
            float halfWidth = _chargeWidth * 0.5f;
            float elapsed = 0f;
            while (elapsed < _chargeTime)
            {
                float step = Time.deltaTime;
                elapsed += step;
                _agent.Move(direction * (_chargeDistance * step / _chargeTime));
                HitArea.Circle(transform.position, halfWidth, _targetMask, _chargeDamage, _hit);
                yield return null;
            }
        }
    }
}
