using System.Collections;
using BossRaid.Common;
using UnityEngine;

namespace BossRaid.Boss
{
    // 셰이더 속성에 의존하지 않도록 머티리얼 자체를 흰색으로 바꿔 끼운다. 보스 모델이 바뀌어도 그대로 쓰기 위함이다.
    [RequireComponent(typeof(Health))]
    public class BossHitFlash : MonoBehaviour
    {
        [SerializeField] private Renderer[] _renderers;
        [SerializeField] private Material _flashMaterial;
        [SerializeField] private float _flashDuration = 0.1f;

        private Health _health;
        private Material[][] _originalMaterials;
        private Material[][] _flashMaterials;
        private Coroutine _flashRoutine;

        private void Awake()
        {
            _health = GetComponent<Health>();

            // 맞을 때마다 배열을 새로 만들지 않도록 원래 머티리얼과 교체용 배열을 미리 준비한다.
            _originalMaterials = new Material[_renderers.Length][];
            _flashMaterials = new Material[_renderers.Length][];
            for (int i = 0; i < _renderers.Length; i++)
            {
                _originalMaterials[i] = _renderers[i].sharedMaterials;
                _flashMaterials[i] = new Material[_originalMaterials[i].Length];
                for (int j = 0; j < _flashMaterials[i].Length; j++)
                {
                    _flashMaterials[i][j] = _flashMaterial;
                }
            }
        }

        private void OnEnable()
        {
            _health.OnDamaged += HandleDamaged;
        }

        private void OnDisable()
        {
            _health.OnDamaged -= HandleDamaged;

            // 플래시 도중 꺼지면 코루틴이 멈춰 흰색으로 남으므로 원래대로 돌려 둔다.
            if (_flashRoutine != null)
            {
                StopCoroutine(_flashRoutine);
                _flashRoutine = null;
                ApplyMaterials(_originalMaterials);
            }
        }

        private void HandleDamaged(int amount, Vector3 hitPoint)
        {
            // 플래시 도중 다시 맞으면 시간을 처음부터 다시 센다.
            if (_flashRoutine != null) StopCoroutine(_flashRoutine);
            _flashRoutine = StartCoroutine(Flash());
        }

        private IEnumerator Flash()
        {
            ApplyMaterials(_flashMaterials);
            // 플레이어 공격의 히트스톱이 timeScale을 낮추므로, 실제 시간 기준으로 재야 길이가 일정하다.
            yield return new WaitForSecondsRealtime(_flashDuration);
            ApplyMaterials(_originalMaterials);
            _flashRoutine = null;
        }

        private void ApplyMaterials(Material[][] materials)
        {
            for (int i = 0; i < _renderers.Length; i++)
            {
                _renderers[i].sharedMaterials = materials[i];
            }
        }
    }
}
