using System;
using UnityEngine;

namespace BossRaid.Common
{
    // 임시 버전: 개발자 A의 Health가 오면 교체 예정
    public class Health : MonoBehaviour, IDamageable
    {
        [SerializeField] private int _maxHealth = 100;

        public int Current { get; private set; }
        public int Max => _maxHealth;
        public bool IsDead { get; private set; }

        public event Action<int, Vector3> OnDamaged;
        public event Action OnDeath;

        private void Awake()
        {
            Current = _maxHealth;
        }

        public void TakeDamage(int amount, Vector3 hitPoint)
        {
            if (IsDead) return;

            Current = Mathf.Max(0, Current - amount);
            OnDamaged?.Invoke(amount, hitPoint);

            if (Current == 0)
            {
                IsDead = true;
                OnDeath?.Invoke();
            }
        }
    }
}
