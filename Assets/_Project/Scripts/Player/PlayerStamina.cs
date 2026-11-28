using System;
using UnityEngine;
using BossRaid.Common;

namespace BossRaid.Player
{

/// <summary>
/// 스테미나. 공격/회피 시작 시 소모, 행동하지 않으면 잠시 후 회복.
/// 엘든링 방식: 스테미나가 조금이라도 남아 있으면 행동 가능(부족해도 0까지 소모),
/// 0이 되면 탈진(Exhausted)하여 더 오래 기다려야 회복이 시작된다.
/// </summary>
public class PlayerStamina : MonoBehaviour
{
    [SerializeField] float maxStamina = 100f;
    [SerializeField] float regenPerSecond = 35f;
    [SerializeField] float regenDelay = 0.7f;         // 소모 후 회복 시작까지
    [SerializeField] float exhaustedRegenDelay = 1.3f; // 0이 된 후 회복 시작까지

    float current;
    float regenResumeTime;
    PlayerCombat combat;

    public float Max => maxStamina;
    public float Current => current;
    public float Normalized => current / maxStamina;
    public bool IsExhausted { get; private set; }
    /// <summary>행동을 시작할 수 있는지.</summary>
    public bool CanAct => current > 0.01f;

    public event Action<float, float> OnStaminaChanged;

    void Awake()
    {
        current = maxStamina;
        combat = GetComponent<PlayerCombat>();
    }

    void Update()
    {
        // 공격/차지 중에는 회복하지 않음
        if (combat != null && combat.IsAttacking) return;
        if (Time.time < regenResumeTime || current >= maxStamina) return;

        current = Mathf.Min(maxStamina, current + regenPerSecond * Time.deltaTime);
        if (IsExhausted && current > maxStamina * 0.2f) IsExhausted = false;
        OnStaminaChanged?.Invoke(current, maxStamina);
    }

    /// <summary>스테미나 소모. 행동 불가면 false(소모 없음).</summary>
    public bool TrySpend(float cost)
    {
        if (!CanAct) return false;
        current = Mathf.Max(0f, current - cost);
        bool empty = current <= 0.01f;
        if (empty) IsExhausted = true;
        regenResumeTime = Time.time + (empty ? exhaustedRegenDelay : regenDelay);
        OnStaminaChanged?.Invoke(current, maxStamina);
        return true;
    }

    public void ResetStamina()
    {
        current = maxStamina;
        IsExhausted = false;
        OnStaminaChanged?.Invoke(current, maxStamina);
    }
}
}
