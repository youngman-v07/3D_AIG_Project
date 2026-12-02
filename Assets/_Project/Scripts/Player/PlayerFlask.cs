using System;
using UnityEngine;
using UnityEngine.InputSystem;
using BossRaid.Common;

namespace BossRaid.Player
{
    [RequireComponent(typeof(PlayerController), typeof(Health))]
    public class PlayerFlask : MonoBehaviour
    {
        // 재시작 키(R)와 겹치면 결과 화면에서 재시작할 때 시전이 같이 시작된다
        [SerializeField] private Key _drinkKey = Key.Q;
        [SerializeField] private int _maxCharges = 3;
        [SerializeField, Range(0.05f, 1f)] private float _healRatio = 0.4f;
        [SerializeField] private float _drinkDuration = 1.2f;
        [SerializeField, Range(0f, 1f)] private float _drinkMoveMultiplier = 0.3f;

        private Health _health;
        private PlayerController _controller;
        private PlayerCombat _combat;

        private int _charges;
        private float _drinkTimer;

        public int Charges => _charges;
        public int MaxCharges => _maxCharges;
        public bool IsDrinking { get; private set; }

        public event Action<int, int> OnChargesChanged;
        /// <summary>마시기 시작 알림. 값은 마시는 데 걸리는 시간(초).</summary>
        public event Action<float> OnDrinkStarted;

        private void Awake()
        {
            _health = GetComponent<Health>();
            _controller = GetComponent<PlayerController>();
            _combat = GetComponent<PlayerCombat>();
            _charges = _maxCharges;
        }

        private void OnEnable()
        {
            _health.OnDamaged += HandleDamaged;
        }

        private void OnDisable()
        {
            _health.OnDamaged -= HandleDamaged;
        }

        private void Update()
        {
            if (_health.IsDead)
            {
                CancelDrink();
                return;
            }

            if (IsDrinking)
            {
                _drinkTimer -= Time.deltaTime;
                if (_drinkTimer <= 0f) FinishDrink();
                return;
            }

            var keyboard = Keyboard.current;
            if (keyboard != null && keyboard[_drinkKey].wasPressedThisFrame && CanStartDrink()) StartDrink();
        }

        private bool CanStartDrink()
        {
            if (_charges <= 0 || _health.Current >= _health.Max) return false;
            if (_controller.IsDodging || _controller.IsStaggered) return false;
            return _combat == null || !_combat.IsAttacking;
        }

        private void StartDrink()
        {
            IsDrinking = true;
            _drinkTimer = _drinkDuration;
            _controller.SetItemUse(true, _drinkMoveMultiplier);
            OnDrinkStarted?.Invoke(_drinkDuration);
        }

        // 시전 도중 취소되면 소모하지 않아야 피격이 이중으로 불리해지지 않는다
        private void FinishDrink()
        {
            IsDrinking = false;
            _controller.SetItemUse(false, 1f);

            _charges--;
            _health.Heal(Mathf.RoundToInt(_health.Max * _healRatio));
            OnChargesChanged?.Invoke(_charges, _maxCharges);
        }

        private void CancelDrink()
        {
            if (!IsDrinking) return;

            IsDrinking = false;
            _controller.SetItemUse(false, 1f);
        }

        private void HandleDamaged(int amount, Vector3 hitPoint)
        {
            CancelDrink();
        }
    }
}
