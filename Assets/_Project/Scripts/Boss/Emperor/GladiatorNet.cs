using System.Collections;
using System.Collections.Generic;
using BossRaid.Common;
using UnityEngine;

namespace BossRaid.Boss
{
    // 플레이어가 있던 자리에 느린 원형 그물을 던진다. 예고가 길어서 움직이면 피할 수 있다.
    // 플레이어 쪽에 외부에서 쓸 수 있는 이동 감속 API가 없어 지금은 피해만 준다. (SetAttackMotion·SetItemUse는 전투·물약이 매번 덮어쓴다.)
    public class GladiatorNet : MinionAttack
    {
        private const float MinFacingSqrDistance = 0.0001f;

        [SerializeField] private float _attackRange = 10f;
        [SerializeField] private float _cooldown = 4f;
        [SerializeField] private float _telegraphTime = 1.2f;
        [SerializeField] private float _radius = 2f;
        [SerializeField] private int _damage = 6;
        [SerializeField] private float _recoverTime = 0.5f;
        [SerializeField] private LayerMask _targetMask;
        [SerializeField] private GroundTelegraph _telegraph;

        private readonly HashSet<IDamageable> _hit = new HashSet<IDamageable>();

        public override float AttackRange => _attackRange;
        public override float Cooldown => _cooldown;

        public override IEnumerator Execute(Transform target)
        {
            // 위치를 예고 시작 순간에 고정해야 플레이어가 원을 보고 빠져나갈 수 있다.
            Vector3 center = target.position;
            FaceTowards(center);

            _telegraph.ShowCircle(center, _radius);
            yield return _telegraph.Fill(_telegraphTime);
            _telegraph.Hide();

            _hit.Clear();
            HitArea.Circle(center, _radius, _targetMask, _damage, _hit);
            yield return new WaitForSeconds(_recoverTime);
        }

        public override void Cancel()
        {
            _telegraph.Hide();
        }

        private void FaceTowards(Vector3 point)
        {
            Vector3 toPoint = point - transform.position;
            toPoint.y = 0f;
            if (toPoint.sqrMagnitude < MinFacingSqrDistance) return;

            transform.rotation = Quaternion.LookRotation(toPoint);
        }
    }
}
