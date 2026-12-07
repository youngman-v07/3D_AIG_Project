using System;
using System.Collections;
using System.Collections.Generic;
using BossRaid.Common;
using UnityEngine;
using UnityEngine.Events;

namespace BossRaid.Boss
{
    // 가로 베기 → 세로 베기 → 직선 검기를 연달아 내리치는 근거리 3연속. 모양이 달라 한 번 피해도 다음 모양을 새로 읽어야 한다.
    public class SwordTriplePattern : GatedPattern
    {
        private const int MaxHits = 8;
        private const float Half = 0.5f;

        private enum Shape { Sector, Strip }

        [Serializable]
        private class Strike
        {
            [SerializeField] private Shape _shape;
            [SerializeField] private float _telegraphTime;
            [SerializeField] private float _radius;
            [SerializeField] private float _angle;
            [SerializeField] private float _width;
            [SerializeField] private float _length;
            [SerializeField] private int _damage;

            public Strike(Shape shape, float telegraphTime, float radius, float angle, float width, float length, int damage)
            {
                _shape = shape;
                _telegraphTime = telegraphTime;
                _radius = radius;
                _angle = angle;
                _width = width;
                _length = length;
                _damage = damage;
            }

            public Shape Shape => _shape;
            public float TelegraphTime => _telegraphTime;
            public float Radius => _radius;
            public float Angle => _angle;
            public float Width => _width;
            public float Length => _length;
            public int Damage => _damage;
        }

        // 다음 타격까지의 간격(예고 시간)은 플레이어 피격 무적 0.6초보다 길어야 다음 타격이 막히지 않는다.
        // 검기는 날아가는 투사체 대신 띠 판정으로 처리해 예고·피해·거리를 이 표 하나로 조정한다.
        [SerializeField] private Strike[] _strikes =
        {
            new Strike(Shape.Sector, 0.8f, 5f, 120f, 0f, 0f, 20),
            new Strike(Shape.Strip, 0.7f, 0f, 0f, 2f, 6f, 20),
            new Strike(Shape.Strip, 1.2f, 0f, 0f, 3f, 25f, 35)
        };
        // 설계상 근거리 선호(5~12m)라 너무 멀면 고르지 않는다. 상한은 AttackRange가 맡는다.
        [SerializeField, Min(0f)] private float _minRange = 5f;
        [SerializeField] private float _hitHeight = 2f;
        [SerializeField] private GroundTelegraph _telegraph;
        // 모델링 단계에서 모션을 연결할 지점. 인자는 몇 번째 타격 예고인지.
        [SerializeField] private UnityEvent<int> _onWindup;
        [SerializeField] private UnityEvent _onStrike;
        [SerializeField] private UnityEvent _onTaunt;

        private readonly Collider[] _buffer = new Collider[MaxHits];
        private readonly HashSet<IDamageable> _alreadyHit = new HashSet<IDamageable>();

        public override float MinRange => _minRange;
        public UnityEvent<int> OnWindup => _onWindup;
        public UnityEvent OnStrike => _onStrike;
        public UnityEvent OnTaunt => _onTaunt;

        public override IEnumerator Execute(Transform target)
        {
            yield return Gate.Acquire(this);

            for (int i = 0; i < _strikes.Length; i++)
            {
                Strike strike = _strikes[i];
                // 타격마다 방향을 다시 잡되, 예고 중에는 고정해야 보고 피할 수 있다.
                FaceFlat(target.position);
                Vector3 origin = GroundPosition;
                Vector3 direction = transform.forward;

                _onWindup.Invoke(i);
                Show(strike, origin, direction);
                yield return _telegraph.Fill(strike.TelegraphTime);

                _onStrike.Invoke();
                // 한 번의 타격이 대상당 1회만 들어가도록 타격마다 비운다.
                _alreadyHit.Clear();
                Hit(strike, origin, direction);
                _telegraph.Hide();
            }

            Gate.Release(this);
            _onTaunt.Invoke();
        }

        protected override void Cleanup()
        {
            _telegraph.Hide();
        }

        private void Show(Strike strike, Vector3 origin, Vector3 direction)
        {
            if (strike.Shape == Shape.Sector)
            {
                _telegraph.ShowSector(origin, transform.eulerAngles.y, strike.Radius, strike.Angle);
                return;
            }
            _telegraph.ShowStrip(origin, direction, strike.Width, strike.Length);
        }

        private void Hit(Strike strike, Vector3 origin, Vector3 direction)
        {
            if (strike.Shape == Shape.Sector)
            {
                HitArea.Sector(transform.position, direction, strike.Radius, strike.Angle, TargetMask, strike.Damage, _alreadyHit);
                return;
            }

            // HitArea에 직사각형 판정이 없어 상자로 직접 겹침을 본다. 띠와 같은 폭·길이라 예고와 판정이 어긋나지 않는다.
            Vector3 center = origin + direction * (strike.Length * Half) + Vector3.up * (_hitHeight * Half);
            Vector3 halfExtents = new Vector3(strike.Width * Half, _hitHeight * Half, strike.Length * Half);
            int count = Physics.OverlapBoxNonAlloc(center, halfExtents, _buffer, Quaternion.LookRotation(direction),
                TargetMask, QueryTriggerInteraction.Ignore);
            for (int i = 0; i < count; i++)
            {
                IDamageable damageable = _buffer[i].GetComponentInParent<IDamageable>();
                if (damageable == null || !_alreadyHit.Add(damageable)) continue;

                damageable.TakeDamage(strike.Damage, _buffer[i].ClosestPoint(origin));
            }
        }
    }
}
