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
        [SerializeField, Range(0f, 1f)] private float _startAlpha = 0.1f;
        [SerializeField, Range(0f, 1f)] private float _endAlpha = 0.6f;
        [SerializeField] private Color _telegraphColor = Color.red;
        // 바닥과 겹쳐 깜빡이는 Z-fighting을 피하려고 살짝 띄운다.
        [SerializeField] private float _groundOffset = 0.02f;
        [SerializeField] private LayerMask _targetMask;
        [SerializeField] private Renderer _telegraphRenderer;

        // 현재 프로젝트에 URP가 설치되어 있지 않아 내장 파이프라인 셰이더의 색상 속성을 쓴다.
        private static readonly int ColorId = Shader.PropertyToID("_Color");

        private readonly Collider[] _hitBuffer = new Collider[MaxHitBuffer];
        private readonly IDamageable[] _damagedBuffer = new IDamageable[MaxHitBuffer];
        private MaterialPropertyBlock _block;

        private void Awake()
        {
            _block = new MaterialPropertyBlock();
            _telegraphRenderer.enabled = false;
        }

        public override IEnumerator Execute(Transform target)
        {
            yield return ShowTelegraph();
            ApplyDamage();
        }

        private IEnumerator ShowTelegraph()
        {
            Transform disc = _telegraphRenderer.transform;
            PlaceDisc(disc);

            // 원판의 두께(y)는 씬에서 정한 값을 유지하고 지름만 맞춘다.
            float diameter = _radius * 2f;
            disc.localScale = new Vector3(diameter, disc.localScale.y, diameter);

            SetAlpha(_startAlpha);
            _telegraphRenderer.enabled = true;

            float elapsed = 0f;
            while (elapsed < _telegraphTime)
            {
                elapsed += Time.deltaTime;
                // 예고가 실제 피해 범위(보스 위치 기준)와 어긋나지 않도록 매 프레임 따라간다.
                PlaceDisc(disc);
                SetAlpha(Mathf.Lerp(_startAlpha, _endAlpha, elapsed / _telegraphTime));
                yield return null;
            }

            _telegraphRenderer.enabled = false;
        }

        private void PlaceDisc(Transform disc)
        {
            disc.position = new Vector3(transform.position.x, _groundOffset, transform.position.z);
        }

        private void SetAlpha(float alpha)
        {
            Color color = _telegraphColor;
            color.a = alpha;
            _telegraphRenderer.GetPropertyBlock(_block);
            _block.SetColor(ColorId, color);
            _telegraphRenderer.SetPropertyBlock(_block);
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
