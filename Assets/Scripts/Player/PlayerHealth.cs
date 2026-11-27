using System;
using UnityEngine;

/// <summary>
/// 플레이어 체력. 보스(개발자 B)는 TakeDamage(amount)를 호출하면 된다.
/// 회피 무적 / 피격 후 짧은 무적 시간 / 사망 이벤트 제공.
/// </summary>
public class PlayerHealth : MonoBehaviour
{
    [SerializeField] float maxHealth = 100f;
    [SerializeField] float hurtInvincibleTime = 0.6f;

    float current;
    float invincibleUntil;
    bool dodgeInvincible;

    public float Max => maxHealth;
    public float Current => current;
    public float Normalized => current / maxHealth;
    public bool IsDead { get; private set; }
    public bool IsInvincible => dodgeInvincible || Time.time < invincibleUntil;

    /// <summary>(현재 체력, 최대 체력)</summary>
    public event Action<float, float> OnHealthChanged;
    public event Action<float> OnDamaged;
    public event Action OnDeath;

    void Awake() => current = maxHealth;

    /// <summary>회피 구르기 중 무적 on/off (PlayerController가 호출).</summary>
    public void SetDodgeInvincible(bool value) => dodgeInvincible = value;

    /// <summary>보스 공격이 호출. 무적 상태면 false 반환(회피 성공).</summary>
    public bool TakeDamage(float amount)
    {
        if (IsDead || IsInvincible || amount <= 0f) return false;

        current = Mathf.Max(0f, current - amount);
        invincibleUntil = Time.time + hurtInvincibleTime;
        OnDamaged?.Invoke(amount);
        OnHealthChanged?.Invoke(current, maxHealth);

        if (current <= 0f)
        {
            IsDead = true;
            OnDeath?.Invoke();
        }
        return true;
    }

    public void Heal(float amount)
    {
        if (IsDead) return;
        current = Mathf.Min(maxHealth, current + amount);
        OnHealthChanged?.Invoke(current, maxHealth);
    }

    /// <summary>재도전용 초기화.</summary>
    public void ResetHealth()
    {
        IsDead = false;
        current = maxHealth;
        invincibleUntil = 0f;
        OnHealthChanged?.Invoke(current, maxHealth);
    }
}
