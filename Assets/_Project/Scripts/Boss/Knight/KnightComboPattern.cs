using System;
using System.Collections;
using System.Collections.Generic;
using BossRaid.Common;
using UnityEngine;

namespace BossRaid.Boss
{
    // 두 번 베고 잠깐 뜸을 들인 뒤 크게 한 번 베는 근접 연타.
    public class KnightComboPattern : GatedPattern
    {
        [Serializable]
        private class Slash
        {
            [SerializeField] private float _telegraphTime;
            [SerializeField] private float _radius;
            [SerializeField] private int _damage;

            public Slash(float telegraphTime, float radius, int damage)
            {
                _telegraphTime = telegraphTime;
                _radius = radius;
                _damage = damage;
            }

            public float TelegraphTime => _telegraphTime;
            public float Radius => _radius;
            public int Damage => _damage;
        }

        // 타격 간격(다음 예고 시간)은 플레이어 피격 무적 0.6초보다 길어야 다음 타격이 막히지 않는다.
        [SerializeField] private Slash[] _slashes =
        {
            new Slash(0.8f, 4.5f, 15),
            new Slash(0.7f, 4.5f, 15),
            new Slash(1.2f, 5.5f, 30)
        };
        [SerializeField, Range(1f, 360f)] private float _angle = 120f;
        [SerializeField] private GroundTelegraph _telegraph;

        private readonly HashSet<IDamageable> _alreadyHit = new HashSet<IDamageable>();
        private KnightMotion _motion;

        private void Awake()
        {
            _motion = GetComponent<KnightMotion>();
        }

        public override IEnumerator Execute(Transform target)
        {
            yield return Gate.Acquire(this);

            for (int i = 0; i < _slashes.Length; i++)
            {
                Slash slash = _slashes[i];
                // 타격마다 방향을 다시 잡되, 예고 중에는 고정해야 보고 피할 수 있다.
                FaceFlat(target.position);
                _motion.Windup(KnightAction.Combo, i, slash.TelegraphTime);
                _telegraph.ShowSector(GroundPosition, transform.eulerAngles.y, slash.Radius, _angle);
                yield return _telegraph.Fill(slash.TelegraphTime);

                _motion.Strike();
                _alreadyHit.Clear();
                HitArea.Sector(transform.position, transform.forward, slash.Radius, _angle, TargetMask, slash.Damage, _alreadyHit);
                _telegraph.Hide();
            }

            Gate.Release(this);
        }

        protected override void Cleanup()
        {
            _telegraph.Hide();
            _motion.Rest();
        }
    }
}
