using System.Collections;
using System.Collections.Generic;
using BossRaid.Common;
using UnityEngine;

namespace BossRaid.Boss
{
    // 검은 늑대: 입에 문 검으로 넓고 빠르게 두 번 베고, 몸을 돌려 전방위를 벤다.
    public class WolfBladeComboPattern : GatedPattern
    {
        private const float HitHeight = 1f;

        // 입에 문 검의 칼끝이 닿는 거리에 맞춘다. 작으면 칼날이 지나가는데도 안 맞는다.
        [SerializeField] private float _sectorRadius = 7.5f;
        [SerializeField, Range(1f, 360f)] private float _sectorAngle = 140f;
        [SerializeField] private float _firstTelegraphTime = 0.6f;
        [SerializeField] private float _secondTelegraphTime = 0.5f;
        // 1타와 2타 사이(쉼 + 2타 예고)는 플레이어 피격 무적 0.6초보다 길어야 2타가 들어간다.
        [SerializeField] private float _comboPause = 0.15f;
        [SerializeField] private int _slashDamage = 18;
        [SerializeField] private float _spinRadius = 6.5f;
        [SerializeField] private float _spinTelegraphTime = 1f;
        [SerializeField] private int _spinDamage = 30;
        [SerializeField] private float _spinTime = 0.25f;
        [SerializeField] private GroundTelegraph _telegraph;

        private readonly HashSet<IDamageable> _alreadyHit = new HashSet<IDamageable>();
        private WolfMotion _motion;

        private void Awake()
        {
            _motion = GetComponent<WolfMotion>();
        }

        public override IEnumerator Execute(Transform target)
        {
            yield return Gate.Acquire(this);

            yield return Slash(target, 0, _firstTelegraphTime);
            yield return new WaitForSeconds(_comboPause);
            yield return Slash(target, 1, _secondTelegraphTime);

            _motion.Windup(WolfAction.Slash, 2, _spinTelegraphTime);
            _telegraph.ShowCircle(GroundPosition, _spinRadius);
            yield return _telegraph.Fill(_spinTelegraphTime);

            _motion.Strike();
            _alreadyHit.Clear();
            HitArea.Circle(GroundPosition + Vector3.up * HitHeight, _spinRadius, TargetMask, _spinDamage, _alreadyHit);
            _telegraph.Hide();
            Gate.Release(this);
            // 몸을 한 바퀴 돌리는 동작은 클립에 들어 있어, 끝날 때까지 기다리기만 한다.
            yield return new WaitForSeconds(_spinTime);
        }

        protected override void Cleanup()
        {
            _telegraph.Hide();
            _motion.Rest();
        }

        private IEnumerator Slash(Transform target, int hit, float telegraphTime)
        {
            // 타격마다 방향을 다시 잡되, 예고 중에는 고정한다.
            FaceFlat(target.position);
            _motion.Windup(WolfAction.Slash, hit, telegraphTime);
            _telegraph.ShowSector(GroundPosition, transform.eulerAngles.y, _sectorRadius, _sectorAngle);
            yield return _telegraph.Fill(telegraphTime);

            _motion.Strike();
            _alreadyHit.Clear();
            HitArea.Sector(GroundPosition + Vector3.up * HitHeight, transform.forward, _sectorRadius, _sectorAngle,
                TargetMask, _slashDamage, _alreadyHit);
            _telegraph.Hide();
        }
    }
}
