using System.Collections;
using System.Collections.Generic;
using BossRaid.Common;
using UnityEngine;
using UnityEngine.Events;

namespace BossRaid.Boss
{
    // 왕홀을 들어 플레이어가 서 있던 자리에 낙뢰를 연달아 세 번 떨군다. 예고 시작 순간의 위치로 고정해, 달리는 플레이어를 따라가 맞히지 않는다.
    public class LightningPattern : GatedPattern
    {
        [SerializeField] private float _telegraphTime = 1.0f;
        // 낙뢰 사이 간격. 플레이어 피격 무적 0.6초보다 길어야 연속으로 맞아도 다음 낙뢰가 무적에 먹히지 않는다.
        [SerializeField] private float _interval = 0.65f;
        [SerializeField] private float _radius = 2.5f;
        [SerializeField] private int _damage = 20;
        [SerializeField] private float _visualTime = 0.3f;
        // 설계상 7m 이상 거리에서 선호하는 원거리 패턴이라 가까우면 고르지 않는다.
        [SerializeField, Min(0f)] private float _minRange = 7f;
        // 낙뢰가 동시에 예고를 띄우므로 개수만큼 예고가 필요하다. 배열 길이가 곧 낙뢰 횟수다.
        [SerializeField] private GroundTelegraph[] _telegraphs;
        [SerializeField] private SummonPool _boltPool;
        // 모델링 단계에서 왕홀 모션을 연결할 지점.
        [SerializeField] private UnityEvent _onScepter;
        [SerializeField] private UnityEvent _onTaunt;

        private readonly HashSet<IDamageable> _alreadyHit = new HashSet<IDamageable>();
        private int _pending;

        public override float MinRange => _minRange;
        public UnityEvent OnScepter => _onScepter;
        public UnityEvent OnTaunt => _onTaunt;

        public override IEnumerator Execute(Transform target)
        {
            yield return Gate.Acquire(this);

            FaceFlat(target.position);
            _onScepter.Invoke();
            _pending = 0;
            for (int i = 0; i < _telegraphs.Length; i++)
            {
                Vector3 center = new Vector3(target.position.x, 0f, target.position.z);
                _pending++;
                StartCoroutine(Bolt(_telegraphs[i], center));
                yield return new WaitForSeconds(_interval);
            }

            while (_pending > 0) yield return null;

            Gate.Release(this);
            _onTaunt.Invoke();
        }

        protected override void Cleanup()
        {
            // 진행 중인 낙뢰 코루틴이 끊기면 예고와 풀에서 빌린 번개가 남는다.
            StopAllCoroutines();
            _pending = 0;
            for (int i = 0; i < _telegraphs.Length; i++) _telegraphs[i].Hide();
            _boltPool.ReturnAll();
        }

        private IEnumerator Bolt(GroundTelegraph telegraph, Vector3 center)
        {
            telegraph.ShowCircle(center, _radius);
            yield return telegraph.Fill(_telegraphTime);
            telegraph.Hide();

            GameObject bolt = _boltPool.Rent(center, Quaternion.identity);
            // 낙뢰마다 별개의 공격이라 대상당 1회 기록을 새로 시작한다.
            _alreadyHit.Clear();
            HitArea.Circle(center, _radius, TargetMask, _damage, _alreadyHit);

            yield return new WaitForSeconds(_visualTime);
            _boltPool.Return(bolt);
            _pending--;
        }
    }
}
