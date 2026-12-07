using System.Collections;
using System.Collections.Generic;
using BossRaid.Common;
using UnityEngine;
using UnityEngine.Events;

namespace BossRaid.Boss
{
    // 플레이어가 서 있던 자리에 로마 기둥을 내리꽂는다. 예고 시작 순간의 위치로 고정해, 움직이는 플레이어를 억지로 따라가 맞히지 않는다.
    public class PillarSlamPattern : GatedPattern
    {
        [SerializeField] private float _telegraphTime = 1.5f;
        [SerializeField] private float _radius = 4f;
        [SerializeField] private int _damage = 35;
        [SerializeField] private float _dropHeight = 12f;
        // 떨어지는 시간이 길면 예고 끝과 타격이 어긋나 보이므로 짧게 둔다.
        [SerializeField] private float _dropTime = 0.15f;
        [SerializeField] private float _standTime = 3f;
        [SerializeField] private SummonPool _pillarPool;
        [SerializeField] private GroundTelegraph _telegraph;
        [SerializeField] private UnityEvent _onWindup;
        [SerializeField] private UnityEvent _onTaunt;

        private readonly HashSet<IDamageable> _alreadyHit = new HashSet<IDamageable>();

        public UnityEvent OnWindup => _onWindup;
        public UnityEvent OnTaunt => _onTaunt;

        public override IEnumerator Execute(Transform target)
        {
            yield return Gate.Acquire(this);

            Vector3 center = new Vector3(target.position.x, 0f, target.position.z);
            _onWindup.Invoke();
            _telegraph.ShowCircle(center, _radius);
            yield return _telegraph.Fill(_telegraphTime);

            Vector3 skyPosition = center + Vector3.up * _dropHeight;
            GameObject pillar = _pillarPool.Rent(skyPosition, Quaternion.identity);
            yield return Drop(pillar.transform, skyPosition, center);

            _telegraph.Hide();
            _alreadyHit.Clear();
            HitArea.Circle(center, _radius, TargetMask, _damage, _alreadyHit);
            // 기둥은 후딜과 다음 패턴 동안에도 남아 있어야 해서 Execute와 별개로 반환을 예약한다.
            StartCoroutine(ReturnAfterStand(pillar));

            Gate.Release(this);
            _onTaunt.Invoke();
        }

        protected override void Cleanup()
        {
            _telegraph.Hide();
            // 반환 대기 중인 코루틴이 다시 대여된 기둥을 일찍 거두지 않게 함께 끊는다.
            StopAllCoroutines();
            _pillarPool.ReturnAll();
        }

        private IEnumerator Drop(Transform pillar, Vector3 from, Vector3 to)
        {
            float elapsed = 0f;
            while (elapsed < _dropTime)
            {
                elapsed += Time.deltaTime;
                // 가속해서 떨어져야 내리찍는 느낌이 난다.
                float t = Mathf.Clamp01(elapsed / _dropTime);
                pillar.position = Vector3.Lerp(from, to, t * t);
                yield return null;
            }
            pillar.position = to;
        }

        private IEnumerator ReturnAfterStand(GameObject pillar)
        {
            yield return new WaitForSeconds(_standTime);
            _pillarPool.Return(pillar);
        }
    }
}
