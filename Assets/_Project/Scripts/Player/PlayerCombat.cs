using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;
using BossRaid.Common;

namespace BossRaid.Player
{

/// <summary>
/// 기본 공격(좌클릭, 3타 콤보) + 차지 강공격(우클릭을 누르고 있다가 떼면 발동).
/// 공격은 선딜(windup) → 판정(active) → 후딜(recovery) 로 구성되어 느리지만 묵직하다.
/// 애니메이션 에셋이 없어도 임시 대검을 코드로 휘두르고(몸통 비틀기 + 팔로스루 + 궤적) 보여준다.
/// 나중에 Animator를 붙일 때는 Animate 부분만 교체하면 된다.
/// </summary>
[RequireComponent(typeof(PlayerController))]
public class PlayerCombat : MonoBehaviour
{
    [System.Serializable]
    public class AttackData
    {
        public string name;
        public float damage = 20f;
        public float staminaCost = 15f;
        public float windup = 0.2f;     // 선딜
        public float active = 0.15f;    // 판정 시간(= 베는 시간)
        public float recovery = 0.35f;  // 후딜
        public float range = 2.8f;
        [Range(10f, 360f)] public float angle = 110f;
        public float lungeSpeed = 3f;   // 판정 중 전진 속도
        public float moveMultiplier = 0f;
        public bool heavy;
        [Tooltip("몸통 비틀기 총 각도(도). +면 왼쪽→오른쪽으로 베는 방향")]
        public float bodyTwist = 0f;
        // 임시 대검 자세 (플레이어 로컬 오일러각). pitch(-)=칼끝이 위, yaw=좌우, roll=칼날 회전
        public Vector3 swingStart;
        public Vector3 swingEnd;
        public Vector3 posStart = new Vector3(0f, 1.3f, 0.2f);
        public Vector3 posEnd = new Vector3(0f, 1.1f, 0.35f);
    }

    [Header("Light Combo (Left Click)")]
    [SerializeField] AttackData[] slashes =
    {
        // 1타: 오른쪽 위 → 왼쪽 아래 대각 베기
        new AttackData { name = "Slash 1 (diagonal)", damage = 18f, staminaCost = 12f, windup = 0.22f, active = 0.17f, recovery = 0.32f, bodyTwist = -70f,
            swingStart = new Vector3(-80f, 75f, 35f), swingEnd = new Vector3(40f, -70f, -25f),
            posStart = new Vector3(0.4f, 1.55f, -0.05f), posEnd = new Vector3(-0.25f, 0.95f, 0.4f) },
        // 2타: 왼쪽 → 오른쪽 수평 베기
        new AttackData { name = "Slash 2 (horizontal)", damage = 22f, staminaCost = 14f, windup = 0.2f, active = 0.17f, recovery = 0.32f, bodyTwist = 80f,
            swingStart = new Vector3(-5f, -95f, 90f), swingEnd = new Vector3(5f, 90f, 90f),
            posStart = new Vector3(-0.45f, 1.2f, 0.0f), posEnd = new Vector3(0.4f, 1.2f, 0.35f) },
        // 3타: 머리 위에서 내려찍는 마무리 (크게 느림)
        new AttackData { name = "Slash 3 (overhead finisher)", damage = 40f, staminaCost = 22f, windup = 0.4f, active = 0.2f, recovery = 0.6f,
            range = 3.2f, angle = 120f, lungeSpeed = 4f, bodyTwist = 0f,
            swingStart = new Vector3(-170f, 0f, 90f), swingEnd = new Vector3(50f, 0f, 90f),
            posStart = new Vector3(0f, 1.95f, -0.15f), posEnd = new Vector3(0f, 0.85f, 0.55f) },
    };
    [SerializeField] float comboInputWindow = 0.25f;

    [Header("Heavy Attack (Hold Right Click -> Release)")]
    [SerializeField] AttackData heavyAttack = new AttackData
    {
        name = "Heavy", damage = 70f, staminaCost = 30f, windup = 0f, active = 0.12f, recovery = 0.45f,
        range = 3.4f, angle = 140f, lungeSpeed = 5f, heavy = true, bodyTwist = -50f,
        swingStart = new Vector3(-170f, 45f, 70f), swingEnd = new Vector3(55f, -30f, 70f),
        posStart = new Vector3(0.25f, 2.0f, -0.25f), posEnd = new Vector3(-0.1f, 0.8f, 0.6f),
    };
    [SerializeField] float chargeTimeMax = 1.2f;       // 최대 차지까지 걸리는 시간
    [SerializeField] float chargeMoveMultiplier = 0.3f;  // 차지 중 이동 속도 비율
    [SerializeField] float minChargeDamage = 40f;      // 거의 안 모았을 때
    [SerializeField] float maxChargeDamage = 120f;     // 완전 차지
    [SerializeField] float chargeRaiseTime = 0.12f;  // 칼을 들어 올리는 시간

    [Header("Feel")]
    // 규약: 보스 몸체는 "Boss" 레이어. 레이어가 아직 없으면 전체 검사로 대체.
    [SerializeField] string bossLayerName = "Boss";
    int hitMask;
    [SerializeField] float hitStopDuration = 0.06f;
    [SerializeField] float heavyHitStopDuration = 0.14f;
    [SerializeField] float cameraShakeLight = 0.08f;
    [SerializeField] float cameraShakeHeavy = 0.3f;

    [Header("Visual")]
    // 애니메이션 모델을 쓰면 코드로 만든 임시 대검과 몸통 비틀기가 모델 동작과 겹치므로 끈다
    [SerializeField] bool _useProceduralPose = true;

    [Header("References")]
    [SerializeField] Transform weaponPivot;

    // 대기 자세 (등에 멘 칼)
    static readonly Vector3 RestPos = new Vector3(0.35f, 1.2f, -0.25f);
    static readonly Quaternion RestRot = Quaternion.Euler(-140f, 15f, 25f);

    enum Phase { Idle, Charging, Windup, Active, Recovery }

    PlayerController player;
    Health health;
    PlayerStamina stamina;
    ThirdPersonCamera cam;
    TrailRenderer trail;
    Renderer bladeRenderer;
    Color bladeBaseColor;
    Phase phase = Phase.Idle;
    AttackData current;
    float currentDamage;
    float phaseTimer;
    int comboIndex;
    float comboResetTimer;
    bool bufferedLight, bufferedHeavy;
    float bufferTime;
    readonly HashSet<IDamageable> hitThisSwing = new HashSet<IDamageable>();
    float hitStopRemaining;
    float shakeTime, shakePower;
    Vector3 poseFromPos;
    Quaternion poseFromRot;
    float baseYaw;
    float chargeTimer;
    float windupTwistFrom;
    Vector3 heavyBlendPos;
    Quaternion heavyBlendRot;
    float heavyTwistFrom;

    public bool IsAttacking => phase != Phase.Idle;
    public bool IsCharging => phase == Phase.Charging;
    /// <summary>0~1 차지 게이지 (HUD용).</summary>
    public float ChargeNormalized => phase == Phase.Charging ? Mathf.Clamp01(chargeTimer / chargeTimeMax) : 0f;
    /// <summary>회피로 공격을 끊을 수 있는지 (판정 중이 아닐 때).</summary>
    public bool CanCancelWithDodge => phase != Phase.Active;
    public event System.Action<AttackData, IDamageable> OnHit;
    /// <summary>공격 시작 알림. 두 번째 값은 약공격 콤보 순번이고, 강공격은 -1.</summary>
    public event System.Action<AttackData, int> OnAttackStarted;

    void Awake()
    {
        player = GetComponent<PlayerController>();
        health = GetComponent<Health>();
        stamina = GetComponent<PlayerStamina>();
        cam = FindFirstObjectByType<ThirdPersonCamera>();
        hitMask = LayerMask.GetMask(bossLayerName);
        if (hitMask == 0) hitMask = ~0;
        if (weaponPivot == null) weaponPivot = _useProceduralPose ? BuildPlaceholderSword() : BuildEmptyPivot();
        weaponPivot.localPosition = RestPos;
        weaponPivot.localRotation = RestRot;
    }

    void Update()
    {
        if (health != null && health.IsDead) { CancelAttack(); return; }

        UpdateShake();
        if (hitStopRemaining > 0f)
        {
            hitStopRemaining -= Time.unscaledDeltaTime;
            if (hitStopRemaining <= 0f) Time.timeScale = 1f;
        }

        ReadInput();

        if (phase == Phase.Idle)
        {
            if (comboResetTimer > 0f && (comboResetTimer -= Time.deltaTime) <= 0f) comboIndex = 0;
            float k = 1f - Mathf.Exp(-10f * Time.deltaTime);
            weaponPivot.localPosition = Vector3.Lerp(weaponPivot.localPosition, RestPos, k);
            weaponPivot.localRotation = Quaternion.Slerp(weaponPivot.localRotation, RestRot, k);
            SetBladeGlow(0f);
            TryStartFromBuffer();
            return;
        }

        // 엘든링식: 우클릭은 가벼운 공격의 선딜/후딜을 즉시 끊고 바로 차지 시작
        if (bufferedHeavy && !player.IsDodging && (stamina == null || stamina.CanAct) &&
            ((phase == Phase.Windup && !current.heavy) ||
             (phase == Phase.Recovery && (!current.heavy || phaseTimer <= current.recovery * 0.5f))))
        {
            bufferedHeavy = false;
            SetTrail(false);
            StartCharge();
        }

        switch (phase)
        {
            case Phase.Charging: UpdateCharging(); break;
            case Phase.Windup: UpdateWindup(); break;
            case Phase.Active: UpdateActive(); break;
            case Phase.Recovery: UpdateRecovery(); break;
        }
    }

    // ---------------- 단계별 동작 ----------------
    void UpdateCharging()
    {
        chargeTimer += Time.deltaTime;
        float c = ChargeNormalized;

        // 카메라 방향으로 서서히 몸을 돌림 (보스를 향해 자세 잡기)
        Vector3 aim = player.CameraTransform != null ? player.CameraTransform.forward : transform.forward;
        baseYaw = Mathf.MoveTowardsAngle(baseYaw, Quaternion.LookRotation(Flat(aim)).eulerAngles.y, 540f * Time.deltaTime);

        // 칼을 뒤로 크게 젖혀 올림 + 차지가 찰수록 떨림
        float t = Mathf.Clamp01(chargeTimer / chargeRaiseTime);
        float e = Mathf.SmoothStep(0f, 1f, t);
        Vector3 pos = Vector3.Lerp(poseFromPos, heavyAttack.posStart, e);
        Quaternion rot = Quaternion.Slerp(poseFromRot, Quaternion.Euler(heavyAttack.swingStart), e);
        float tremble = c * 0.025f;
        pos += Random.insideUnitSphere * tremble;
        SetPose(pos, rot);
        SetBladeGlow(c);

        // 몸을 살짝 뒤로 비틀며 힘 모으기
        float chargeTwist = _useProceduralPose ? heavyAttack.bodyTwist * -0.5f * e : 0f;
        transform.rotation = Quaternion.Euler(0f, baseYaw + chargeTwist, 0f);

        player.SetAttackMotion(chargeMoveMultiplier, Vector3.zero);

        var mouse = Mouse.current;
        bool held = mouse != null && mouse.rightButton.isPressed && Cursor.lockState == CursorLockMode.Locked;
        if (!held) ReleaseCharge();
    }

    void ReleaseCharge()
    {
        float c = ChargeNormalized;
        currentDamage = Mathf.Lerp(minChargeDamage, maxChargeDamage, c);
        // 현재 자세에서 이어서 바로 내려치기
        poseFromPos = weaponPivot.localPosition;
        poseFromRot = weaponPivot.localRotation;
        hitThisSwing.Clear();
        current = heavyAttack;
        // 떼는 즉시 휘두르기 시작 (선딜 없음). 현재 자세에서 베기 궤적으로 빠르게 합류.
        heavyBlendRot = poseFromRot; heavyBlendPos = poseFromPos;
        heavyTwistFrom = baseYaw; // 이미 틀어진 몸통 각도에서 이어서
        SetTrail(true);
        EnterPhase(Phase.Active, heavyAttack.active);
        OnAttackStarted?.Invoke(heavyAttack, -1);
    }

    void UpdateWindup()
    {
        phaseTimer -= Time.deltaTime;
        float t = 1f - Mathf.Clamp01(phaseTimer / current.windup);
        // 준비: 약간 더 뒤로 젖혔다가 자리 잡는 "예비 동작"(easeOutBack)
        float e = current.heavy ? t : EaseOutBack(t, 1.4f);
        SetPose(Vector3.LerpUnclamped(poseFromPos, current.posStart, e),
                Quaternion.SlerpUnclamped(poseFromRot, Quaternion.Euler(current.swingStart), e));
        ApplyBodyTwist(Mathf.Lerp(windupTwistFrom, -0.5f, Mathf.SmoothStep(0f, 1f, t)));
        if (!current.heavy) player.SetAttackMotion(current.moveMultiplier, Vector3.zero);
        else player.SetAttackMotion(0f, Vector3.zero);
        if (phaseTimer <= 0f) { SetTrail(true); EnterPhase(Phase.Active, current.active); }
    }

    void UpdateActive()
    {
        phaseTimer -= Time.deltaTime;
        float t = 1f - Mathf.Clamp01(phaseTimer / current.active);
        // 가속하며 베는 동작: 시작은 부드럽고 끝으로 갈수록 빨라짐
        float e = Mathf.Pow(t, current.heavy ? 1.1f : 1.8f); // 강공격은 떼자마자 바로 내려감
        // 손이 직선이 아니라 호를 그리며 앞으로 뻗음
        Vector3 pos = Vector3.Lerp(current.posStart, current.posEnd, e) + transform.InverseTransformDirection(Flat(transform.forward)) * (0.3f * Mathf.Sin(t * Mathf.PI));
        Quaternion rot = Quaternion.Slerp(Quaternion.Euler(current.swingStart), Quaternion.Euler(current.swingEnd), e);
        if (current.heavy)
        {
            // 차지 자세에서 끊김 없이 베기 궤적으로 합류
            float w = 1f - Mathf.SmoothStep(0f, 1f, Mathf.Clamp01(t / 0.3f));
            pos = Vector3.Lerp(pos, heavyBlendPos, w);
            rot = Quaternion.Slerp(rot, heavyBlendRot, w);
        }
        SetPose(pos, rot);
        ApplyBodyTwist(Mathf.Lerp(-0.5f, 0.5f, e));
        player.SetAttackMotion(current.moveMultiplier, Flat(Quaternion.Euler(0, baseYaw, 0) * Vector3.forward) * current.lungeSpeed);
        DoHitDetection();
        if (phaseTimer <= 0f) { SetTrail(false); EnterPhase(Phase.Recovery, current.recovery); }
    }

    void UpdateRecovery()
    {
        phaseTimer -= Time.deltaTime;
        float t = 1f - Mathf.Clamp01(phaseTimer / current.recovery);

        // 팔로스루: 베기 끝을 지나 조금 더 나아갔다가(오버슈트) 힘을 빼며 자세를 푼다
        Quaternion endRot = Quaternion.Euler(current.swingEnd);
        Quaternion overRot = Quaternion.SlerpUnclamped(Quaternion.Euler(current.swingStart), endRot, 1.12f);
        Vector3 overPos = Vector3.LerpUnclamped(current.posStart, current.posEnd, 1.1f);
        Quaternion settleRot = Quaternion.Slerp(endRot, RestRot, 0.4f);
        Vector3 settlePos = Vector3.Lerp(current.posEnd, new Vector3(0.3f, 1.15f, 0.1f), 0.6f);

        float over = Mathf.SmoothStep(0f, 1f, Mathf.Clamp01(t / 0.2f));
        float settle = Mathf.SmoothStep(0f, 1f, Mathf.Clamp01((t - 0.3f) / 0.7f));
        Quaternion rot = Quaternion.Slerp(Quaternion.Slerp(endRot, overRot, over), settleRot, settle);
        Vector3 pos = Vector3.Lerp(Vector3.Lerp(current.posEnd, overPos, over), settlePos, settle);
        SetPose(pos, rot);

        // 몸은 끝 방향에서 정면으로 천천히 복귀
        ApplyBodyTwist(Mathf.Lerp(0.5f, 0.15f, settle));
        player.SetAttackMotion(0.3f, Vector3.zero);

        if (phaseTimer <= current.recovery * 0.45f) TryStartFromBuffer(); // 후딜 후반부터 다음 입력 허용
        if (phase == Phase.Recovery && phaseTimer <= 0f) EndAttack(true);
    }

    // ---------------- 입력 ----------------
    void ReadInput()
    {
        var mouse = Mouse.current;
        if (mouse == null || Cursor.lockState != CursorLockMode.Locked) return;
        if (mouse.leftButton.wasPressedThisFrame) { bufferedLight = true; bufferedHeavy = false; bufferTime = Time.time; }
        if (mouse.rightButton.wasPressedThisFrame) { bufferedHeavy = true; bufferedLight = false; bufferTime = Time.time; }
        if (Time.time - bufferTime > comboInputWindow + 0.15f) { bufferedLight = bufferedHeavy = false; }
    }

    void TryStartFromBuffer()
    {
        if (player.IsDodging || player.IsStaggered || player.IsUsingItem) return;
        if (!bufferedHeavy && !bufferedLight) return;
        if (stamina != null && !stamina.CanAct) { bufferedHeavy = bufferedLight = false; return; } // 스테미나 부족

        if (phase == Phase.Recovery) AdvanceCombo();

        if (bufferedHeavy) { bufferedHeavy = false; StartCharge(); }
        else
        {
            bufferedLight = false;
            StartAttack(slashes[comboIndex % slashes.Length]);
        }
    }

    void AdvanceCombo()
    {
        if (current != null && !current.heavy)
        {
            comboIndex = (comboIndex + 1) % slashes.Length;
            comboResetTimer = comboIndex == 0 ? 0f : comboInputWindow;
        }
        else { comboIndex = 0; comboResetTimer = 0f; }
    }

    void StartCharge()
    {
        if (stamina != null && !stamina.TrySpend(heavyAttack.staminaCost)) return;
        comboIndex = 0; comboResetTimer = 0f;
        chargeTimer = 0f;
        baseYaw = transform.eulerAngles.y;
        poseFromPos = weaponPivot.localPosition;
        poseFromRot = weaponPivot.localRotation;
        phase = Phase.Charging;
    }

    void StartAttack(AttackData data)
    {
        if (stamina != null && !stamina.TrySpend(data.staminaCost)) return;
        current = data;
        currentDamage = data.damage;
        hitThisSwing.Clear();
        Vector3 aim = player.CameraTransform != null ? player.CameraTransform.forward : transform.forward;
        aim.y = 0f;
        if (player.MoveInput.sqrMagnitude > 0.01f) aim = player.CameraRelative(player.MoveInput);
        if (aim.sqrMagnitude > 0.001f) transform.rotation = Quaternion.LookRotation(aim.normalized, Vector3.up);
        baseYaw = transform.eulerAngles.y;
        windupTwistFrom = 0f;

        poseFromPos = weaponPivot.localPosition;
        poseFromRot = weaponPivot.localRotation;
        EnterPhase(Phase.Windup, data.windup);
        OnAttackStarted?.Invoke(data, System.Array.IndexOf(slashes, data));
    }

    void EnterPhase(Phase next, float duration)
    {
        phase = next;
        phaseTimer = Mathf.Max(0.01f, duration);
    }

    void EndAttack(bool advanceCombo)
    {
        if (advanceCombo) AdvanceCombo(); else comboIndex = 0;
        phase = Phase.Idle;
        SetTrail(false);
        player.SetAttackMotion(1f, Vector3.zero);
    }

    /// <summary>회피/사망 등으로 공격 취소.</summary>
    public void CancelAttack()
    {
        if (phase == Phase.Idle) return;
        comboIndex = 0;
        comboResetTimer = 0f;
        bufferedLight = bufferedHeavy = false;
        phase = Phase.Idle;
        SetTrail(false);
        SetBladeGlow(0f);
        player.SetAttackMotion(1f, Vector3.zero);
    }

    // ---------------- 판정 ----------------
    void DoHitDetection()
    {
        Vector3 origin = transform.position + Vector3.up * 1f;
        Vector3 fwd = Quaternion.Euler(0, baseYaw, 0) * Vector3.forward;
        float scale = current.heavy ? Mathf.Lerp(0.9f, 1.2f, Mathf.InverseLerp(minChargeDamage, maxChargeDamage, currentDamage)) : 1f;
        var cols = Physics.OverlapSphere(origin, current.range * scale, hitMask, QueryTriggerInteraction.Collide);
        foreach (var c in cols)
        {
            if (c.transform.IsChildOf(transform)) continue;
            var target = c.GetComponentInParent<IDamageable>();
            if (target == null || hitThisSwing.Contains(target)) continue;

            Vector3 closest = c.ClosestPoint(origin);
            Vector3 to = closest - transform.position; to.y = 0f;
            if (to.sqrMagnitude > 0.0001f && Vector3.Angle(fwd, to) > current.angle * 0.5f) continue;

            hitThisSwing.Add(target);
            target.TakeDamage(Mathf.RoundToInt(currentDamage), closest);
            OnHit?.Invoke(current, target);
            HitFeedback(current.heavy);
        }
    }

    // ---------------- 타격감 ----------------
    void HitFeedback(bool isHeavy)
    {
        hitStopRemaining = isHeavy ? heavyHitStopDuration : hitStopDuration;
        Time.timeScale = 0.05f;
        shakeTime = isHeavy ? 0.3f : 0.15f;
        shakePower = isHeavy ? cameraShakeHeavy : cameraShakeLight;
    }

    void UpdateShake()
    {
        if (cam == null) return;
        if (shakeTime > 0f)
        {
            shakeTime -= Time.unscaledDeltaTime;
            cam.ShakeOffset = Random.insideUnitSphere * shakePower * Mathf.Clamp01(shakeTime / 0.3f + 0.2f);
        }
        else cam.ShakeOffset = Vector3.zero;
    }

    void OnDisable() { if (hitStopRemaining > 0f) Time.timeScale = 1f; }

    // ---------------- 유틸 / 임시 모델 ----------------
    void SetPose(Vector3 pos, Quaternion rot)
    {
        if (!_useProceduralPose) return;
        weaponPivot.localPosition = pos;
        weaponPivot.localRotation = rot;
    }

    /// <param name="n">-0.5(준비) ~ +0.5(끝) 범위의 몸통 비틀기 비율</param>
    void ApplyBodyTwist(float n)
    {
        if (!_useProceduralPose) { transform.rotation = Quaternion.Euler(0f, baseYaw, 0f); return; }
        transform.rotation = Quaternion.Euler(0f, baseYaw + current.bodyTwist * n, 0f);
    }

    static Vector3 Flat(Vector3 v) { v.y = 0f; return v.sqrMagnitude > 0.0001f ? v.normalized : Vector3.forward; }

    static float EaseOutBack(float t, float s)
    {
        float c3 = s + 1f;
        float x = t - 1f;
        return 1f + c3 * x * x * x + s * x * x;
    }

    void SetTrail(bool on)
    {
        if (trail == null) return;
        if (on) trail.Clear();
        trail.emitting = on;
    }

    void SetBladeGlow(float c)
    {
        if (bladeRenderer == null) return;
        Color col = Color.Lerp(bladeBaseColor, new Color(1f, 0.45f, 0.1f), c);
        bladeRenderer.material.color = col;
        if (bladeRenderer.material.HasProperty("_BaseColor")) bladeRenderer.material.SetColor("_BaseColor", col);
    }

    Transform BuildEmptyPivot()
    {
        var pivot = new GameObject("WeaponPivot").transform;
        pivot.SetParent(transform, false);
        return pivot;
    }

    Transform BuildPlaceholderSword()
    {
        var pivot = new GameObject("WeaponPivot").transform; // 손잡이 위치 = 회전 중심
        pivot.SetParent(transform, false);

        bladeBaseColor = new Color(0.75f, 0.78f, 0.85f);
        var blade = Cube("Blade", pivot, new Vector3(0.22f, 0.05f, 2.0f), new Vector3(0f, 0f, 1.35f), bladeBaseColor);
        bladeRenderer = blade.GetComponent<Renderer>();
        Cube("Tip", pivot, new Vector3(0.12f, 0.04f, 0.3f), new Vector3(0f, 0f, 2.45f), new Color(0.85f, 0.88f, 0.95f));
        Cube("Guard", pivot, new Vector3(0.6f, 0.1f, 0.1f), new Vector3(0f, 0f, 0.3f), new Color(0.25f, 0.2f, 0.12f));
        Cube("Grip", pivot, new Vector3(0.09f, 0.09f, 0.55f), Vector3.zero, new Color(0.2f, 0.12f, 0.08f));

        var tip = new GameObject("TrailPoint").transform;
        tip.SetParent(pivot, false);
        tip.localPosition = new Vector3(0f, 0f, 2.4f);
        trail = tip.gameObject.AddComponent<TrailRenderer>();
        trail.time = 0.2f;
        trail.minVertexDistance = 0.02f;
        trail.widthCurve = new AnimationCurve(new Keyframe(0f, 0.9f), new Keyframe(1f, 0f));
        var grad = new Gradient();
        grad.SetKeys(
            new[] { new GradientColorKey(new Color(1f, 0.95f, 0.8f), 0f), new GradientColorKey(new Color(1f, 0.6f, 0.2f), 1f) },
            new[] { new GradientAlphaKey(0.85f, 0f), new GradientAlphaKey(0f, 1f) });
        trail.colorGradient = grad;
        var shader = Shader.Find("Sprites/Default");
        if (shader != null) trail.material = new Material(shader);
        trail.emitting = false;
        return pivot;
    }

    static Transform Cube(string name, Transform parent, Vector3 scale, Vector3 pos, Color color)
    {
        var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
        go.name = name;
        Destroy(go.GetComponent<Collider>());
        go.transform.SetParent(parent, false);
        go.transform.localScale = scale;
        go.transform.localPosition = pos;
        var r = go.GetComponent<Renderer>();
        r.material.color = color;
        if (r.material.HasProperty("_BaseColor")) r.material.SetColor("_BaseColor", color);
        return go.transform;
    }
}
}
