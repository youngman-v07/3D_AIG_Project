using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace BossRaid.Boss
{
    // 플레이어 쪽으로 직선 띠를 예고한 뒤 에너지탄을 쏜다. 띠가 끝까지 차는 순간 발사한다.
    public class MinionRangedAttack : MinionAttack
    {
        private const float MinFacingSqrDistance = 0.0001f;

        [SerializeField] private float _attackRange = 12f;
        [SerializeField] private float _cooldown = 3f;
        [SerializeField] private float _telegraphTime = 0.8f;
        // 띠 길이. 탄이 날아갈 수 있는 거리를 다 그리면 화면이 복잡해져서 사거리만큼만 보여 준다.
        [SerializeField] private float _telegraphLength = 12f;
        [SerializeField] private StraightProjectile _projectilePrefab;
        [SerializeField, Min(1)] private int _poolSize = 2;
        // 탄이 나가는 위치(몸 앞 발광 결정 근처).
        [SerializeField] private Transform _muzzle;
        [SerializeField, Range(0f, 1f)] private float _outlineAlpha = 0.2f;
        [SerializeField, Range(0f, 1f)] private float _fillAlpha = 0.6f;
        [SerializeField] private Color _telegraphColor = Color.red;
        // 바닥과 겹쳐 깜빡이는 Z-fighting을 피하려고 살짝 띄운다.
        [SerializeField] private float _groundOffset = 0.02f;
        [SerializeField] private float _fillHeightOffset = 0.01f;
        [SerializeField] private Renderer _telegraphRenderer;
        [SerializeField] private Renderer _fillRenderer;

        // 보스 예고와 같은 머티리얼(Sprites/Default)을 쓰므로 같은 색상 속성을 쓴다.
        private static readonly int ColorId = Shader.PropertyToID("_Color");

        private readonly Stack<StraightProjectile> _pool = new Stack<StraightProjectile>();
        private MaterialPropertyBlock _block;
        private Transform _outline, _fill;

        public override float AttackRange => _attackRange;
        public override float Cooldown => _cooldown;

        private void Awake()
        {
            _block = new MaterialPropertyBlock();
            _outline = _telegraphRenderer.transform;
            _fill = _fillRenderer.transform;
            for (int i = 0; i < _poolSize; i++)
            {
                StraightProjectile projectile = Instantiate(_projectilePrefab);
                projectile.gameObject.SetActive(false);
                _pool.Push(projectile);
            }
            SetTelegraphVisible(false);
        }

        public override IEnumerator Execute(Transform target)
        {
            // 방향을 예고 시작 순간에 고정해야 플레이어가 띠를 보고 옆으로 빠질 수 있다.
            Vector3 direction = target.position - transform.position;
            direction.y = 0f;
            if (direction.sqrMagnitude < MinFacingSqrDistance) direction = transform.forward;
            direction.Normalize();
            transform.rotation = Quaternion.LookRotation(direction);

            Quaternion rotation = Quaternion.LookRotation(direction);
            Vector3 origin = new Vector3(transform.position.x, _groundOffset, transform.position.z);
            Vector3 fillOrigin = origin + Vector3.up * _fillHeightOffset;

            PlaceStrip(_outline, origin, rotation, _telegraphLength);
            PlaceStrip(_fill, fillOrigin, rotation, 0f);
            SetAlpha(_telegraphRenderer, _outlineAlpha);
            SetAlpha(_fillRenderer, _fillAlpha);
            SetTelegraphVisible(true);

            float elapsed = 0f;
            while (elapsed < _telegraphTime)
            {
                elapsed += Time.deltaTime;
                // 채움이 끝까지 닿는 순간 쏘므로, 남은 시간을 그대로 보여 주도록 선형으로 늘린다.
                PlaceStrip(_fill, fillOrigin, rotation, Mathf.Lerp(0f, _telegraphLength, elapsed / _telegraphTime));
                yield return null;
            }

            SetTelegraphVisible(false);
            Fire(direction);
        }

        public override void Cancel()
        {
            SetTelegraphVisible(false);
        }

        private void Fire(Vector3 direction)
        {
            // 풀이 비면 쏘지 않는다. 동시에 날아가는 탄이 풀 크기를 넘지 않게 _poolSize를 정한다.
            if (_pool.Count == 0) return;

            _pool.Pop().Launch(_muzzle.position, direction, ReturnToPool);
        }

        private void ReturnToPool(StraightProjectile projectile)
        {
            _pool.Push(projectile);
        }

        // 스케일은 중심 기준으로 늘어나므로, 미니언 쪽 끝을 고정하려고 길이의 절반만큼 앞으로 옮긴다.
        private void PlaceStrip(Transform strip, Vector3 origin, Quaternion rotation, float length)
        {
            strip.SetPositionAndRotation(origin + rotation * Vector3.forward * (length * 0.5f), rotation);
            strip.localScale = new Vector3(_projectilePrefab.Radius * 2f, strip.localScale.y, length);
        }

        private void SetTelegraphVisible(bool visible)
        {
            _telegraphRenderer.enabled = visible;
            _fillRenderer.enabled = visible;
        }

        private void SetAlpha(Renderer target, float alpha)
        {
            Color color = _telegraphColor;
            color.a = alpha;
            target.GetPropertyBlock(_block);
            _block.SetColor(ColorId, color);
            target.SetPropertyBlock(_block);
        }
    }
}
