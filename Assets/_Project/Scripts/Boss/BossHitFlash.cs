using System.Collections;
using BossRaid.Common;
using BossRaid.Player;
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
        // 무적인 보스는 OnDamaged가 오지 않아서, 플레이어의 타격 이벤트로 맞았다는 걸 알아낸다.
        [SerializeField] private PlayerCombat _playerCombat;
        [SerializeField] private Material _shieldFlashMaterial;

        private Health _health;
        // 소환 페이즈가 없는 보스에도 붙일 수 있도록 없으면 null로 둔다.
        private BossPhase _phase;
        private Material[][] _originalMaterials;
        private Material[][] _flashMaterials;
        private Material[][] _shieldFlashMaterials;
        private Coroutine _flashRoutine;

        // 발광 색을 MaterialPropertyBlock으로 바꾸는 BossGlow가 읽는다. 블록이 플래시 머티리얼에도 걸려 색이 물들기 때문이다.
        public bool IsFlashing => _flashRoutine != null;

        private void Awake()
        {
            _health = GetComponent<Health>();
            _phase = GetComponent<BossPhase>();

            // 맞을 때마다 배열을 새로 만들지 않도록 원래 머티리얼과 교체용 배열을 미리 준비한다.
            _originalMaterials = new Material[_renderers.Length][];
            for (int i = 0; i < _renderers.Length; i++) _originalMaterials[i] = _renderers[i].sharedMaterials;
            _flashMaterials = BuildReplacement(_flashMaterial);
            _shieldFlashMaterials = BuildReplacement(_shieldFlashMaterial);
        }

        private Material[][] BuildReplacement(Material material)
        {
            Material[][] result = new Material[_renderers.Length][];
            for (int i = 0; i < _renderers.Length; i++)
            {
                result[i] = new Material[_originalMaterials[i].Length];
                for (int j = 0; j < result[i].Length; j++) result[i][j] = material;
            }
            return result;
        }

        private void OnEnable()
        {
            _health.OnDamaged += HandleDamaged;
            if (_playerCombat != null) _playerCombat.OnHit += HandlePlayerHit;
        }

        private void OnDisable()
        {
            _health.OnDamaged -= HandleDamaged;
            if (_playerCombat != null) _playerCombat.OnHit -= HandlePlayerHit;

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
            StartFlash(_flashMaterials);
        }

        // 보호막 중에는 HP가 그대로라 흰 플래시 대신 청록 플래시로 "막혔다"는 걸 보여 준다.
        private void HandlePlayerHit(PlayerCombat.AttackData attack, IDamageable target)
        {
            if (_phase == null || !_phase.IsShielded || !ReferenceEquals(target, _health)) return;

            StartFlash(_shieldFlashMaterials);
        }

        private void StartFlash(Material[][] materials)
        {
            // 플래시 도중 다시 맞으면 시간을 처음부터 다시 센다.
            if (_flashRoutine != null) StopCoroutine(_flashRoutine);
            _flashRoutine = StartCoroutine(Flash(materials));
        }

        private IEnumerator Flash(Material[][] materials)
        {
            ApplyMaterials(materials);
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
