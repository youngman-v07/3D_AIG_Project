using System.Collections;
using System.Collections.Generic;
using BossRaid.Common;
using UnityEngine;

namespace BossRaid.Boss
{
    // 검은 늑대: 입에 문 검으로 넓고 빠르게 두 번 베고, 몸을 돌려 전방위를 벤다.
    public class WolfBladeComboPattern : GatedPattern
    {
        private const float FullTurn = 360f;
        private const float HitHeight = 1f;

        [SerializeField] private float _sectorRadius = 6f;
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
        [SerializeField] private PlaceholderSword _sword;
        // 전방위 베기가 보이도록 돌리는 몸. 루트를 돌리면 에이전트의 방향이 흔들려 자식을 돌린다.
        [SerializeField] private Transform _body;

        private readonly HashSet<IDamageable> _alreadyHit = new HashSet<IDamageable>();
        private Quaternion _bodyRest;

        private void Awake()
        {
            _bodyRest = _body.localRotation;
        }

        public override IEnumerator Execute(Transform target)
        {
            yield return Gate.Acquire(this);

            yield return Slash(target, _firstTelegraphTime);
            yield return new WaitForSeconds(_comboPause);
            yield return Slash(target, _secondTelegraphTime);

            _sword.Windup(_spinTelegraphTime);
            _telegraph.ShowCircle(GroundPosition, _spinRadius);
            yield return _telegraph.Fill(_spinTelegraphTime);

            _sword.Strike();
            _alreadyHit.Clear();
            HitArea.Circle(GroundPosition + Vector3.up * HitHeight, _spinRadius, TargetMask, _spinDamage, _alreadyHit);
            _telegraph.Hide();
            Gate.Release(this);
            yield return Spin();
        }

        protected override void Cleanup()
        {
            _telegraph.Hide();
            _sword.Rest();
            _body.localRotation = _bodyRest;
        }

        private IEnumerator Slash(Transform target, float telegraphTime)
        {
            // 타격마다 방향을 다시 잡되, 예고 중에는 고정한다.
            FaceFlat(target.position);
            _sword.Windup(telegraphTime);
            _telegraph.ShowSector(GroundPosition, transform.eulerAngles.y, _sectorRadius, _sectorAngle);
            yield return _telegraph.Fill(telegraphTime);

            _sword.Strike();
            _alreadyHit.Clear();
            HitArea.Sector(GroundPosition + Vector3.up * HitHeight, transform.forward, _sectorRadius, _sectorAngle,
                TargetMask, _slashDamage, _alreadyHit);
            _telegraph.Hide();
        }

        private IEnumerator Spin()
        {
            float elapsed = 0f;
            while (elapsed < _spinTime)
            {
                elapsed += Time.deltaTime;
                _body.localRotation = _bodyRest * Quaternion.Euler(0f, FullTurn * Mathf.Clamp01(elapsed / _spinTime), 0f);
                yield return null;
            }
            _body.localRotation = _bodyRest;
        }
    }
}
