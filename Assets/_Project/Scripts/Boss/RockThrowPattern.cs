using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace BossRaid.Boss
{
    // 바닥에서 바위를 뽑아 플레이어가 있던 자리로 던진다. 착지점 원이 꽉 차는 순간 바위가 떨어진다.
    public class RockThrowPattern : BossPattern
    {
        [SerializeField] private ArcProjectile _rockPrefab;
        [SerializeField, Min(1)] private int _poolSize = 4;
        // 들어 올리는 예고 시간. 이 시간이 끝나는 순간 던진다.
        [SerializeField] private float _telegraphTime = 1.2f;
        [SerializeField] private float _flightTime = 0.8f;
        // 코앞에서 바위를 던지면 어색해서, 플레이어가 이만큼 떨어져 있을 때만 이 패턴을 고른다.
        [SerializeField, Min(0f)] private float _minRange = 10f;
        // 손이 바닥을 긁고 올라오는 시점에 바위가 손에 나타나도록, 예고 시간 중 이 비율이 지나면 보인다.
        [SerializeField, Range(0f, 1f)] private float _pickupFraction = 0.35f;
        // 손에 붙어 있는 바위 모양. 던지는 순간 숨기고 풀의 투사체가 그 자리에서 출발한다.
        [SerializeField] private Transform _heldRock;
        [SerializeField, Range(0f, 1f)] private float _outlineAlpha = 0.2f;
        [SerializeField, Range(0f, 1f)] private float _fillAlpha = 0.6f;
        [SerializeField] private Color _telegraphColor = Color.red;
        // 바닥과 겹쳐 깜빡이는 Z-fighting을 피하려고 살짝 띄운다.
        [SerializeField] private float _groundOffset = 0.02f;
        // 채움 원이 범위 원과 같은 높이면 서로 Z-fighting이 나서 조금 더 띄운다.
        [SerializeField] private float _fillHeightOffset = 0.01f;
        [SerializeField] private Renderer _telegraphRenderer;
        [SerializeField] private Renderer _fillRenderer;

        // 다른 패턴과 같은 머티리얼(Sprites/Default)을 쓰므로 같은 색상 속성을 쓴다.
        private static readonly int ColorId = Shader.PropertyToID("_Color");
        private const float MinFacingSqrDistance = 0.0001f;

        private readonly Stack<ArcProjectile> _pool = new Stack<ArcProjectile>();
        private MaterialPropertyBlock _block;
        private BossMotion _motion;
        private Transform _outline, _fill;

        public override float MinRange => _minRange;

        private void Awake()
        {
            _block = new MaterialPropertyBlock();
            _motion = GetComponent<BossMotion>();
            _outline = _telegraphRenderer.transform;
            _fill = _fillRenderer.transform;
            for (int i = 0; i < _poolSize; i++)
            {
                ArcProjectile rock = Instantiate(_rockPrefab);
                rock.gameObject.SetActive(false);
                _pool.Push(rock);
            }
            SetTelegraphVisible(false);
            _heldRock.gameObject.SetActive(false);
        }

        public override IEnumerator Execute(Transform target)
        {
            // 착지점을 예고 시작 순간에 고정해야 플레이어가 원을 보고 빠져나갈 수 있다.
            Vector3 landPoint = new Vector3(target.position.x, 0f, target.position.z);
            Face(landPoint);
            _motion.Play(MotionClipId.RockThrow, _telegraphTime);

            float diameter = _rockPrefab.Radius * 2f;
            float total = _telegraphTime + _flightTime;
            PlaceDiscs(landPoint);
            SetDiameter(_outline, diameter);
            SetDiameter(_fill, 0f);
            SetAlpha(_telegraphRenderer, _outlineAlpha);
            SetAlpha(_fillRenderer, _fillAlpha);
            SetTelegraphVisible(true);

            bool thrown = false;
            float elapsed = 0f;
            while (elapsed < total)
            {
                elapsed += Time.deltaTime;
                if (!_heldRock.gameObject.activeSelf && !thrown && elapsed >= _telegraphTime * _pickupFraction)
                {
                    _heldRock.gameObject.SetActive(true);
                }
                if (!thrown && elapsed >= _telegraphTime)
                {
                    thrown = true;
                    Throw(landPoint, total - elapsed);
                }
                // 채움이 꽉 차는 순간 바위가 떨어지므로, 남은 시간을 그대로 보여 주도록 선형으로 키운다.
                SetDiameter(_fill, Mathf.Lerp(0f, diameter, elapsed / total));
                yield return null;
            }

            SetTelegraphVisible(false);
        }

        public override void Cancel()
        {
            SetTelegraphVisible(false);
            _heldRock.gameObject.SetActive(false);
            _motion.Stop();
        }

        private void Throw(Vector3 landPoint, float flightTime)
        {
            _heldRock.gameObject.SetActive(false);
            // 풀이 비면 던지지 않는다. 동시에 날아가는 바위가 풀 크기를 넘지 않게 _poolSize를 정한다.
            if (_pool.Count == 0) return;

            ArcProjectile rock = _pool.Pop();
            rock.transform.rotation = _heldRock.rotation;
            rock.Launch(_heldRock.position, landPoint, flightTime, ReturnToPool);
        }

        private void ReturnToPool(ArcProjectile rock)
        {
            _pool.Push(rock);
        }

        private void Face(Vector3 point)
        {
            Vector3 toPoint = point - transform.position;
            toPoint.y = 0f;
            if (toPoint.sqrMagnitude < MinFacingSqrDistance) return;

            transform.rotation = Quaternion.LookRotation(toPoint);
        }

        private void PlaceDiscs(Vector3 landPoint)
        {
            Vector3 position = new Vector3(landPoint.x, _groundOffset, landPoint.z);
            _outline.position = position;
            _fill.position = position + Vector3.up * _fillHeightOffset;
        }

        private static void SetDiameter(Transform disc, float diameter)
        {
            disc.localScale = new Vector3(diameter, disc.localScale.y, diameter);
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
