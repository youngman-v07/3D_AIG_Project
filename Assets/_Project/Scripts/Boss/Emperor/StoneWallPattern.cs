using System.Collections;
using System.Collections.Generic;
using BossRaid.Common;
using UnityEngine;
using UnityEngine.Events;

namespace BossRaid.Boss
{
    // 돌벽 두 개가 3m 틈을 두고 앞으로 밀려온다. 틈의 위치는 예고 시작 순간에 정해져 예고 중에 바뀌지 않으므로, 읽고 그 자리로 파고들면 피할 수 있다.
    public class StoneWallPattern : GatedPattern
    {
        private const int MaxHits = 8;
        private const float Half = 0.5f;

        [SerializeField] private float _telegraphTime = 1.0f;
        [SerializeField] private float _stripWidth = 10f;
        [SerializeField] private float _length = 18f;
        [SerializeField] private float _gapWidth = 3f;
        // 틈이 매번 정중앙이면 한 자리에서 계속 피할 수 있어 좌우로 흔든다. 두 벽이 최소 폭을 갖도록 코드에서 한 번 더 제한한다.
        [SerializeField] private float _gapShift = 2f;
        [SerializeField] private float _pushTime = 0.5f;
        [SerializeField] private float _wallHeight = 3f;
        [SerializeField] private float _wallThickness = 1.5f;
        [SerializeField] private float _hitHeight = 2f;
        [SerializeField] private int _damage = 30;
        // 설계상 근거리 선호(5~12m)라 너무 멀면 고르지 않는다. 상한은 AttackRange가 맡는다.
        [SerializeField, Min(0f)] private float _minRange = 5f;
        // 띠 하나로는 가운데 틈을 비워 그릴 수 없어 벽마다 예고를 따로 쓴다.
        [SerializeField] private GroundTelegraph _leftTelegraph;
        [SerializeField] private GroundTelegraph _rightTelegraph;
        // 벽 프리팹은 가로·높이·두께 1짜리로 만들고 크기는 패턴이 맞춘다. 이 패턴 전용 풀을 쓴다.
        [SerializeField] private SummonPool _wallPool;
        [SerializeField] private UnityEvent _onWindup;
        [SerializeField] private UnityEvent _onTaunt;

        private readonly Collider[] _buffer = new Collider[MaxHits];
        private readonly HashSet<IDamageable> _alreadyHit = new HashSet<IDamageable>();
        private readonly Transform[] _walls = new Transform[2];
        private readonly float[] _centers = new float[2];
        private readonly float[] _widths = new float[2];

        public override float MinRange => _minRange;
        public UnityEvent OnWindup => _onWindup;
        public UnityEvent OnTaunt => _onTaunt;

        public override IEnumerator Execute(Transform target)
        {
            yield return Gate.Acquire(this);

            FaceFlat(target.position);
            Vector3 origin = GroundPosition;
            Vector3 direction = transform.forward;
            Vector3 right = Vector3.Cross(Vector3.up, direction);
            PlanWalls();

            _onWindup.Invoke();
            _leftTelegraph.ShowStrip(origin + right * _centers[0], direction, _widths[0], _length);
            _rightTelegraph.ShowStrip(origin + right * _centers[1], direction, _widths[1], _length);
            float elapsed = 0f;
            while (elapsed < _telegraphTime)
            {
                elapsed += Time.deltaTime;
                float t = elapsed / _telegraphTime;
                _leftTelegraph.SetFill(t);
                _rightTelegraph.SetFill(t);
                yield return null;
            }

            yield return Push(origin, direction, right);

            Cleanup();
            Gate.Release(this);
            _onTaunt.Invoke();
        }

        protected override void Cleanup()
        {
            _leftTelegraph.Hide();
            _rightTelegraph.Hide();
            _wallPool.ReturnAll();
        }

        // 플레이어가 틈 안에 서 있으면 두 벽 어느 쪽에도 닿지 않게 좌우 폭과 중심을 미리 계산한다.
        private void PlanWalls()
        {
            float maxShift = Mathf.Max(0f, (_stripWidth - _gapWidth) * Half - _wallThickness);
            float gapCenter = Random.Range(-1f, 1f) * Mathf.Min(_gapShift, maxShift);
            float gapLeft = gapCenter - _gapWidth * Half;
            float gapRight = gapCenter + _gapWidth * Half;
            float edge = _stripWidth * Half;

            _widths[0] = gapLeft + edge;
            _centers[0] = (-edge + gapLeft) * Half;
            _widths[1] = edge - gapRight;
            _centers[1] = (gapRight + edge) * Half;
        }

        private IEnumerator Push(Vector3 origin, Vector3 direction, Vector3 right)
        {
            _alreadyHit.Clear();
            for (int i = 0; i < _walls.Length; i++)
            {
                _walls[i] = _wallPool.Rent(origin, Quaternion.LookRotation(direction)).transform;
                _walls[i].localScale = new Vector3(_widths[i], _wallHeight, _wallThickness);
            }

            float elapsed = 0f;
            while (elapsed < _pushTime)
            {
                elapsed += Time.deltaTime;
                float distance = Mathf.Lerp(0f, _length, elapsed / _pushTime);
                for (int i = 0; i < _walls.Length; i++)
                {
                    Vector3 center = origin + direction * distance + right * _centers[i];
                    _walls[i].position = center + Vector3.up * (_wallHeight * Half);
                    Hit(center, direction, _widths[i]);
                }
                // 채움이 벽을 따라가는 것처럼 보여 어디까지 닿는지 읽힌다.
                float fill = 1f - elapsed / _pushTime;
                _leftTelegraph.SetFill(fill);
                _rightTelegraph.SetFill(fill);
                yield return null;
            }
        }

        // 벽이 지나가는 매 프레임 겹침을 봐야 빠르게 움직이는 벽이 플레이어를 건너뛰지 않는다.
        private void Hit(Vector3 wallBase, Vector3 direction, float width)
        {
            Vector3 center = wallBase + Vector3.up * (_hitHeight * Half);
            Vector3 halfExtents = new Vector3(width * Half, _hitHeight * Half, _wallThickness * Half);
            int count = Physics.OverlapBoxNonAlloc(center, halfExtents, _buffer, Quaternion.LookRotation(direction),
                TargetMask, QueryTriggerInteraction.Ignore);
            for (int i = 0; i < count; i++)
            {
                IDamageable damageable = _buffer[i].GetComponentInParent<IDamageable>();
                if (damageable == null || !_alreadyHit.Add(damageable)) continue;

                // 플레이어 피격 반응은 맞은 점의 반대쪽으로 밀어내므로, 대상 뒤쪽 점을 주면 벽이 나아가는 방향으로 밀린다.
                damageable.TakeDamage(_damage, _buffer[i].bounds.center - direction);
            }
        }
    }
}
