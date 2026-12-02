using UnityEngine;
using UnityEngine.InputSystem;
using BossRaid.Common;

namespace BossRaid.Player
{

/// <summary>
/// 플레이어 이동 + 회피(구르기). 카메라 기준 이동, 중력, 부드러운 회전.
/// 공격 중 이동 제한/전진은 PlayerCombat이 SetAttackMotion()으로 전달한다.
/// </summary>
[RequireComponent(typeof(CharacterController))]
public class PlayerController : MonoBehaviour
{
    [Header("Move")]
    [SerializeField] float moveSpeed = 5.5f;
    [SerializeField] float acceleration = 40f;
    [SerializeField] float rotationSpeed = 14f;
    [SerializeField] float gravity = -25f;

    [Header("Dodge (Spacebar)")]
    [SerializeField] float dodgeDistance = 5f;
    [SerializeField] float dodgeDuration = 0.45f;
    [SerializeField] float dodgeInvincibleTime = 0.3f; // 구르기 시작부터 무적
    [SerializeField] float dodgeCooldown = 0.25f;
    [SerializeField] float dodgeStaminaCost = 20f;

    // 구르기 애니메이션이 있는 모델은 몸 전체를 돌리면 클립과 겹쳐서 끈다
    [SerializeField] bool _spinDuringDodge = true;

    [Header("References")]
    [SerializeField] Transform cameraTransform;

    CharacterController controller;
    PlayerCombat combat;
    Health health;
    PlayerStamina stamina;
    Vector3 planarVelocity;
    float verticalVelocity;

    // 회피 상태
    float dodgeTimer;
    float dodgeCooldownTimer;
    Vector3 dodgeDir;

    // 공격 상태 (PlayerCombat이 설정)
    float attackMoveMultiplier = 1f;
    Vector3 attackLunge;

    // 피격 경직 상태 (PlayerHitReaction이 설정)
    float _staggerTimer;
    float _staggerDuration;
    Vector3 _knockbackStartVelocity;

    bool _isUsingItem;

    public bool IsStaggered => _staggerTimer > 0f;
    public bool IsUsingItem => _isUsingItem;
    public Vector2 MoveInput { get; private set; }
    public Vector3 PlanarVelocity => planarVelocity;
    public Transform CameraTransform => cameraTransform;
    public bool IsDodging => dodgeTimer > 0f;
    public float MoveSpeed => moveSpeed;
    /// <summary>구르기 시작 알림. 값은 구르기 지속 시간(초).</summary>
    public event System.Action<float> OnDodgeStarted;

    void Awake()
    {
        controller = GetComponent<CharacterController>();
        combat = GetComponent<PlayerCombat>();
        health = GetComponent<Health>();
        stamina = GetComponent<PlayerStamina>();
        if (cameraTransform == null && Camera.main != null)
            cameraTransform = Camera.main.transform;
    }

    void Update()
    {
        if (health != null && health.IsDead)
        {
            // 사망: 이동 정지, 중력만 적용
            planarVelocity = Vector3.zero;
            ApplyMotion(Vector3.zero);
            return;
        }

        MoveInput = ReadMoveInput();
        dodgeCooldownTimer -= Time.deltaTime;

        if (IsStaggered)
        {
            UpdateStagger();
            return;
        }

        TryStartDodge();

        if (IsDodging) UpdateDodge();
        else UpdateNormalMove();
    }

    // ---------------- 일반 이동 ----------------
    void UpdateNormalMove()
    {
        Vector3 wishDir = CameraRelative(MoveInput);
        bool attacking = combat != null && combat.IsAttacking;

        Vector3 targetVelocity = wishDir * moveSpeed * attackMoveMultiplier + attackLunge;
        planarVelocity = Vector3.MoveTowards(planarVelocity, targetVelocity, acceleration * Time.deltaTime);
        ApplyMotion(planarVelocity);

        // 공격 중에는 방향을 고정(묵직함), 아닐 때만 회전
        if (!attacking && wishDir.sqrMagnitude > 0.01f)
            RotateTowards(wishDir);
    }

    // ---------------- 회피 ----------------
    void TryStartDodge()
    {
        var kb = Keyboard.current;
        if (kb == null || !kb.spaceKey.wasPressedThisFrame) return;
        if (IsDodging || _isUsingItem || dodgeCooldownTimer > 0f) return;
        if (combat != null && combat.IsAttacking && !combat.CanCancelWithDodge) return;
        if (stamina != null && !stamina.TrySpend(dodgeStaminaCost)) return;

        combat?.CancelAttack();

        // 입력 방향으로, 입력이 없으면 뒤로 구르기
        Vector3 dir = CameraRelative(MoveInput);
        if (dir.sqrMagnitude < 0.01f) dir = -transform.forward;
        dir.y = 0f;
        dodgeDir = dir.normalized;

        transform.rotation = Quaternion.LookRotation(dodgeDir, Vector3.up);
        dodgeTimer = dodgeDuration;
        dodgeCooldownTimer = dodgeDuration + dodgeCooldown;
        if (health != null) health.SetInvincible(true);
        OnDodgeStarted?.Invoke(dodgeDuration);
    }

    void UpdateDodge()
    {
        dodgeTimer -= Time.deltaTime;
        float elapsed = dodgeDuration - dodgeTimer;

        // 시작은 빠르고 끝에서 감속
        float t = Mathf.Clamp01(elapsed / dodgeDuration);
        float speed = (dodgeDistance / dodgeDuration) * Mathf.Lerp(1.5f, 0.5f, t);
        planarVelocity = dodgeDir * speed;
        ApplyMotion(planarVelocity);

        // 구르기 연출: 몸통을 앞으로 한 바퀴
        if (_spinDuringDodge)
        {
            var visual = transform;
            float roll = Mathf.Lerp(0f, 360f, t);
            visual.rotation = Quaternion.LookRotation(dodgeDir, Vector3.up) * Quaternion.Euler(roll, 0f, 0f);
        }

        if (health != null && elapsed >= dodgeInvincibleTime) health.SetInvincible(false);

        if (dodgeTimer <= 0f)
        {
            dodgeTimer = 0f;
            if (health != null) health.SetInvincible(false);
            transform.rotation = Quaternion.LookRotation(dodgeDir, Vector3.up);
            planarVelocity = dodgeDir * moveSpeed * 0.5f;
        }
    }

    /// <summary>아이템 사용 중에는 구르기와 공격을 막고 이동만 느리게 허용한다.</summary>
    public void SetItemUse(bool isUsing, float moveMultiplier)
    {
        _isUsingItem = isUsing;
        attackMoveMultiplier = isUsing ? moveMultiplier : 1f;
        attackLunge = Vector3.zero;
    }

    // ---------------- 피격 경직 ----------------
    /// <summary>경직과 넉백 시작. 진행 중인 구르기는 끊는다.</summary>
    public void ApplyHitReaction(Vector3 direction, float distance, float duration)
    {
        direction.y = 0f;

        // 무적이 끝난 뒤 구르기 후반에 맞을 수 있어서, 구르기 상태를 정리해야 무적이 남지 않는다
        if (IsDodging)
        {
            dodgeTimer = 0f;
            if (health != null) health.SetInvincible(false);
            transform.rotation = Quaternion.LookRotation(dodgeDir, Vector3.up);
        }

        _staggerDuration = Mathf.Max(0.01f, duration);
        _staggerTimer = _staggerDuration;
        // 선형 감속이라 초기 속도를 2배로 잡아야 총 이동거리가 distance가 된다
        _knockbackStartVelocity = direction.normalized * (2f * distance / _staggerDuration);
        attackLunge = Vector3.zero;
        attackMoveMultiplier = 1f;
    }

    void UpdateStagger()
    {
        _staggerTimer = Mathf.Max(0f, _staggerTimer - Time.deltaTime);
        planarVelocity = _knockbackStartVelocity * (_staggerTimer / _staggerDuration);
        ApplyMotion(planarVelocity);
    }

    // ---------------- 공통 ----------------
    void ApplyMotion(Vector3 planar)
    {
        if (controller.isGrounded && verticalVelocity < 0f) verticalVelocity = -2f;
        verticalVelocity += gravity * Time.deltaTime;
        controller.Move((planar + Vector3.up * verticalVelocity) * Time.deltaTime);
    }

    /// <summary>PlayerCombat이 호출: 공격 중 이동 비율과 전진(런지) 속도.</summary>
    public void SetAttackMotion(float moveMultiplier, Vector3 lungeVelocity)
    {
        attackMoveMultiplier = moveMultiplier;
        attackLunge = lungeVelocity;
    }

    /// <summary>이동 방향으로 회전 (공격 등에서 방향 전환이 필요할 때 재사용).</summary>
    public void RotateTowards(Vector3 direction, float speed = -1f)
    {
        direction.y = 0f;
        if (direction.sqrMagnitude < 0.0001f) return;
        if (speed < 0f) speed = rotationSpeed;
        Quaternion target = Quaternion.LookRotation(direction.normalized, Vector3.up);
        transform.rotation = Quaternion.Slerp(transform.rotation, target, 1f - Mathf.Exp(-speed * Time.deltaTime));
    }

    public Vector3 CameraRelative(Vector2 input)
    {
        if (input.sqrMagnitude < 0.0001f) return Vector3.zero;
        Vector3 fwd = cameraTransform != null ? cameraTransform.forward : Vector3.forward;
        Vector3 right = cameraTransform != null ? cameraTransform.right : Vector3.right;
        fwd.y = 0f; right.y = 0f;
        fwd.Normalize(); right.Normalize();
        return Vector3.ClampMagnitude(fwd * input.y + right * input.x, 1f);
    }

    static Vector2 ReadMoveInput()
    {
        var kb = Keyboard.current;
        if (kb == null) return Vector2.zero;
        Vector2 v = Vector2.zero;
        if (kb.wKey.isPressed) v.y += 1f;
        if (kb.sKey.isPressed) v.y -= 1f;
        if (kb.dKey.isPressed) v.x += 1f;
        if (kb.aKey.isPressed) v.x -= 1f;
        return Vector2.ClampMagnitude(v, 1f);
    }
}
}
