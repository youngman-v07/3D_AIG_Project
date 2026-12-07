using System.Collections;
using System.Collections.Generic;
using BossRaid.Common;
using UnityEngine;
using UnityEngine.Events;

namespace BossRaid.Boss
{
    // 긴 띠가 차오른 뒤 창이 보스 쪽부터 일정 간격으로 줄지어 솟는다. 솟는 순서를 보고 띠 밖으로 빠지거나 파도를 앞질러 지나가는 법을 배우게 한다.
    public class SpearRowsPattern : GatedPattern
    {
        private const float Half = 0.5f;

        [SerializeField] private float _telegraphTime = 1.0f;
        [SerializeField] private float _width = 3f;
        [SerializeField] private float _length = 20f;
        [SerializeField] private float _spearSpacing = 2f;
        // 창이 솟는 간격. 이 값이 플레이어 쪽에서 보는 파도의 속도가 된다.
        [SerializeField] private float _riseInterval = 0.2f;
        [SerializeField] private float _riseTime = 0.1f;
        [SerializeField] private float _spearHeight = 3f;
        [SerializeField] private float _standTime = 0.5f;
        [SerializeField] private float _hitRadius = 1.5f;
        [SerializeField] private int _damage = 20;
        // 설계상 7m 이상 거리에서 선호하는 원거리 패턴이라 가까우면 고르지 않는다.
        [SerializeField, Min(0f)] private float _minRange = 7f;
        [SerializeField] private SummonPool _spearPool;
        [SerializeField] private GroundTelegraph _telegraph;
        [SerializeField] private UnityEvent _onWindup;
        [SerializeField] private UnityEvent _onTaunt;

        private readonly HashSet<IDamageable> _alreadyHit = new HashSet<IDamageable>();
        private readonly List<Transform> _risen = new List<Transform>();
        private readonly List<float> _riseStart = new List<float>();

        public override float MinRange => _minRange;
        public UnityEvent OnWindup => _onWindup;
        public UnityEvent OnTaunt => _onTaunt;

        public override IEnumerator Execute(Transform target)
        {
            yield return Gate.Acquire(this);

            FaceFlat(target.position);
            Vector3 origin = GroundPosition;
            Vector3 direction = transform.forward;

            _onWindup.Invoke();
            _telegraph.ShowStrip(origin, direction, _width, _length);
            yield return _telegraph.Fill(_telegraphTime);

            yield return RiseRow(origin, direction);

            yield return new WaitForSeconds(_standTime);
            Cleanup();
            Gate.Release(this);
            _onTaunt.Invoke();
        }

        protected override void Cleanup()
        {
            _telegraph.Hide();
            _spearPool.ReturnAll();
            _risen.Clear();
            _riseStart.Clear();
        }

        private IEnumerator RiseRow(Vector3 origin, Vector3 direction)
        {
            // 한 번의 공격은 대상당 1회만 맞히므로 줄 전체에 하나의 기록을 쓴다.
            _alreadyHit.Clear();
            int spearCount = Mathf.Max(1, Mathf.FloorToInt(_length / _spearSpacing));
            float elapsed = 0f;
            int next = 0;
            while (next < spearCount || IsRising())
            {
                elapsed += Time.deltaTime;
                while (next < spearCount && elapsed >= next * _riseInterval)
                {
                    Spawn(origin + direction * (_spearSpacing * (next + Half)), direction);
                    next++;
                }
                UpdateRising();
                yield return null;
            }
        }

        private void Spawn(Vector3 groundPoint, Vector3 direction)
        {
            GameObject spear = _spearPool.Rent(groundPoint + Vector3.down * _spearHeight, Quaternion.LookRotation(direction));
            _risen.Add(spear.transform);
            _riseStart.Add(Time.time);
            HitArea.Circle(groundPoint, _hitRadius, TargetMask, _damage, _alreadyHit);
        }

        private bool IsRising()
        {
            return _risen.Count > 0 && Time.time - _riseStart[_riseStart.Count - 1] < _riseTime;
        }

        private void UpdateRising()
        {
            for (int i = 0; i < _risen.Count; i++)
            {
                float t = Mathf.Clamp01((Time.time - _riseStart[i]) / _riseTime);
                Vector3 position = _risen[i].position;
                position.y = Mathf.Lerp(-_spearHeight, 0f, t);
                _risen[i].position = position;
            }
        }
    }
}
