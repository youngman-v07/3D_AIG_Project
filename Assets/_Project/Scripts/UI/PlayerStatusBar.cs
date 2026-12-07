using BossRaid.Common;
using BossRaid.Player;
using UnityEngine;

namespace BossRaid.UI
{
    // 플레이어 HP와 스태미나를 룬석 바로 보여 준다. 값은 이벤트로만 받는다.
    public class PlayerStatusBar : MonoBehaviour
    {
        [SerializeField] private Health _health;
        [SerializeField] private PlayerStamina _stamina;
        [SerializeField] private ResourceBar _healthBar;
        [SerializeField] private ResourceBar _staminaBar;
        [SerializeField] private Color _healthColor = new Color(0.8f, 0.14f, 0.12f);
        [SerializeField] private Color _staminaColor = new Color(0.85f, 0.7f, 0.25f);
        // 탈진하면 바 색을 바꿔, 왜 구르기·공격이 안 나가는지 바로 읽히게 한다.
        [SerializeField] private Color _exhaustedColor = new Color(0.55f, 0.3f, 0.2f);

        private bool _showingExhausted;

        private void OnEnable()
        {
            _health.OnDamaged += HandleDamaged;
            _health.OnHealed += HandleHealed;
            _stamina.OnStaminaChanged += HandleStaminaChanged;
        }

        private void OnDisable()
        {
            _health.OnDamaged -= HandleDamaged;
            _health.OnHealed -= HandleHealed;
            _stamina.OnStaminaChanged -= HandleStaminaChanged;
        }

        // Health·스태미나는 Awake에서 값을 채우므로, 모든 Awake가 끝난 Start에서 처음 값을 그린다.
        private void Start()
        {
            _healthBar.SetBaseColor(_healthColor);
            _staminaBar.SetBaseColor(_staminaColor);
            _healthBar.SetRatio((float)_health.Current / _health.Max);
            _staminaBar.SetRatio(_stamina.Normalized);
        }

        private void HandleDamaged(int amount, Vector3 hitPoint)
        {
            RefreshHealth();
        }

        // 물약으로 회복해도 바가 바로 차야, 마신 효과가 다음 피격 전까지 숨어 있지 않다.
        private void HandleHealed(int amount)
        {
            RefreshHealth();
        }

        private void RefreshHealth()
        {
            _healthBar.SetRatio((float)_health.Current / _health.Max);
        }

        private void HandleStaminaChanged(float current, float max)
        {
            _staminaBar.SetRatio(current / max);
            if (_stamina.IsExhausted == _showingExhausted) return;

            _showingExhausted = _stamina.IsExhausted;
            _staminaBar.SetBaseColor(_showingExhausted ? _exhaustedColor : _staminaColor);
        }
    }
}
