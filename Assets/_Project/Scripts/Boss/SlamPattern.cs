using System.Collections;
using BossRaid.Common;
using UnityEngine;

namespace BossRaid.Boss
{
    public class SlamPattern : BossPattern
    {
        private const int MaxHitBuffer = 8;

        [SerializeField] private float _radius = 12f;
        [SerializeField] private int _damage = 25;
        [SerializeField] private float _telegraphTime = 4f;
        [SerializeField, Range(0f, 1f)] private float _outlineAlpha = 0.2f;
        [SerializeField, Range(0f, 1f)] private float _fillAlpha = 0.6f;
        [SerializeField] private Color _telegraphColor = Color.red;
        // 바닥과 겹쳐 깜빡이는 Z-fighting을 피하려고 살짝 띄운다.
        [SerializeField] private float _groundOffset = 0.02f;
        // 채움 원이 범위 원과 같은 높이면 서로 Z-fighting이 나서 조금 더 띄운다.
        [SerializeField] private float _fillHeightOffset = 0.01f;
        [SerializeField] private LayerMask _targetMask;
        // 전체 피해 범위를 보여 주는 원. 기존 씬 참조를 유지하려고 이름을 바꾸지 않았다.
        [SerializeField] private Renderer _telegraphRenderer;
        [SerializeField] private Renderer _fillRenderer;

        // 현재 프로젝트에 URP가 설치되어 있지 않아 내장 파이프라인 셰이더의 색상 속성을 쓴다.
        private static readonly int ColorId = Shader.PropertyToID("_Color");

        private readonly Collider[] _hitBuffer = new Collider[MaxHitBuffer];
        private readonly IDamageable[] _damagedBuffer = new IDamageable[MaxHitBuffer];
        private MaterialPropertyBlock _block;
        private BossMotion _motion;

        private void Awake()
        {
            _block = new MaterialPropertyBlock();
            _motion = GetComponent<BossMotion>();
            _telegraphRenderer.enabled = false;
            _fillRenderer.enabled = false;
        }

        public override IEnumerator Execute(Transform target)
        {
            // 팔을 들어 올리는 모션이 예고 시간 동안 이어지다가, 예고가 끝나는 순간 내리치도록 예고 시간을 넘긴다.
            _motion.Play(MotionClipId.Slam, _telegraphTime);
            yield return ShowTelegraph();
            ApplyDamage();
        }

        public override void Cancel()
        {
            _telegraphRenderer.enabled = false;
            _fillRenderer.enabled = false;
            _motion.Stop();
        }

        private IEnumerator ShowTelegraph()
        {
            Transform outline = _telegraphRenderer.transform;
            Transform fill = _fillRenderer.transform;
            float diameter = _radius * 2f;

            // 원판의 두께(y)는 씬에서 정한 값을 유지하고 지름만 맞춘다.
            SetDiameter(outline, diameter);
            SetDiameter(fill, 0f);
            PlaceDiscs(outline, fill);

            SetAlpha(_telegraphRenderer, _outlineAlpha);
            SetAlpha(_fillRenderer, _fillAlpha);
            _telegraphRenderer.enabled = true;
            _fillRenderer.enabled = true;

            float elapsed = 0f;
            while (elapsed < _telegraphTime)
            {
                elapsed += Time.deltaTime;
                // 예고가 실제 피해 범위(보스 위치 기준)와 어긋나지 않도록 매 프레임 따라간다.
                PlaceDiscs(outline, fill);
                // 채움이 범위에 꽉 차는 순간 타격하므로, 남은 시간을 그대로 보여 주도록 선형으로 키운다.
                SetDiameter(fill, Mathf.Lerp(0f, diameter, elapsed / _telegraphTime));
                yield return null;
            }

            _telegraphRenderer.enabled = false;
            _fillRenderer.enabled = false;
        }

        private void PlaceDiscs(Transform outline, Transform fill)
        {
            Vector3 position = new Vector3(transform.position.x, _groundOffset, transform.position.z);
            outline.position = position;
            fill.position = position + Vector3.up * _fillHeightOffset;
        }

        private static void SetDiameter(Transform disc, float diameter)
        {
            disc.localScale = new Vector3(diameter, disc.localScale.y, diameter);
        }

        private void SetAlpha(Renderer target, float alpha)
        {
            Color color = _telegraphColor;
            color.a = alpha;
            target.GetPropertyBlock(_block);
            _block.SetColor(ColorId, color);
            target.SetPropertyBlock(_block);
        }

        private void ApplyDamage()
        {
            int hitCount = Physics.OverlapSphereNonAlloc(
                transform.position, _radius, _hitBuffer, _targetMask, QueryTriggerInteraction.Ignore);

            // 한 대상에 콜라이더가 여러 개여도 한 번의 공격은 1회만 데미지를 준다.
            int damagedCount = 0;
            for (int i = 0; i < hitCount; i++)
            {
                IDamageable damageable = _hitBuffer[i].GetComponentInParent<IDamageable>();
                if (damageable == null || Contains(damageable, damagedCount)) continue;

                _damagedBuffer[damagedCount++] = damageable;
                damageable.TakeDamage(_damage, _hitBuffer[i].ClosestPoint(transform.position));
            }
        }

        private bool Contains(IDamageable damageable, int count)
        {
            for (int i = 0; i < count; i++)
            {
                if (_damagedBuffer[i] == damageable) return true;
            }
            return false;
        }
    }
}
