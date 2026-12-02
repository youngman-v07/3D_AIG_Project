using System;
using UnityEngine;

namespace BossRaid.Common
{
    // 임시 버전: 개발자 A의 Health가 오면 교체 예정
    public class Health : MonoBehaviour, IDamageable
    {
        [SerializeField] private int _maxHealth = 100;
        // 연속 피격 방지용. 보스는 0, 플레이어는 프리팹/씬에서 값을 준다.
        [SerializeField] private float _hurtInvincibleTime = 0f;

        private bool _forcedInvincible;
        private float _invincibleUntil;

        public int Current { get; private set; }
        public int Max => _maxHealth;
        public bool IsDead { get; private set; }
        public bool IsInvincible => _forcedInvincible || Time.time < _invincibleUntil;

        public event Action<int, Vector3> OnDamaged;
        public event Action OnDeath;
        public event Action<int> OnHealed;

        private void Awake()
        {
            Current = _maxHealth;
        }

        public void TakeDamage(int amount, Vector3 hitPoint)
        {
            if (IsDead || IsInvincible) return;

            Current = Mathf.Max(0, Current - amount);
            _invincibleUntil = Time.time + _hurtInvincibleTime;
            OnDamaged?.Invoke(amount, hitPoint);

            if (Current == 0)
            {
                IsDead = true;
                OnDeath?.Invoke();
            }
        }

        public void Heal(int amount)
        {
            if (IsDead || amount <= 0) return;

            int before = Current;
            Current = Mathf.Min(_maxHealth, Current + amount);

            // 이미 가득 찬 상태면 UI가 불필요하게 갱신되지 않도록 알리지 않는다
            int healed = Current - before;
            if (healed > 0) OnHealed?.Invoke(healed);
        }

        // 회피 구르기처럼 행동 중에만 켜지는 무적
        public void SetInvincible(bool value)
        {
            _forcedInvincible = value;
        }

        public void ResetHealth()
        {
            Current = _maxHealth;
            IsDead = false;
            _invincibleUntil = 0f;
        }
    }
}
