using UnityEngine;
using UnityEngine.InputSystem;
using BossRaid.Common;

namespace BossRaid.Player
{

/// <summary>
/// 3인칭 오비트 카메라. 마우스로 회전, 벽 충돌 시 거리 보정.
/// LateUpdate에서 동작하며, 카메라 흔들림은 ShakeOffset으로 더해진다 (3단계에서 연결).
/// </summary>
public class ThirdPersonCamera : MonoBehaviour
{
    [SerializeField] Transform target;
    [SerializeField] Vector3 pivotOffset = new Vector3(0f, 1.6f, 0f);
    [SerializeField] float distance = 7f;
    [SerializeField] float sensitivity = 0.12f;
    [SerializeField] float minPitch = -15f;
    [SerializeField] float maxPitch = 60f;
    [SerializeField] float followSmooth = 18f;
    [SerializeField] float collisionRadius = 0.3f;
    [SerializeField] LayerMask collisionMask = ~0;
    [SerializeField] bool lockCursor = true;

    [Header("Lock-On")]
    [SerializeField] float _lockPitch = 18f;
    [SerializeField] float _lockYawSmooth = 8f;

    float yaw;
    float pitch = 20f;
    Vector3 smoothedPivot;
    LockOn _lockOn;

    /// <summary>외부(카메라 흔들림)에서 더해주는 오프셋(월드 좌표).</summary>
    public Vector3 ShakeOffset { get; set; }

    public Transform Target { get => target; set => target = value; }
    public float Yaw => yaw;

    void Start()
    {
        if (target != null)
        {
            smoothedPivot = target.position + pivotOffset;
            yaw = target.eulerAngles.y;
            _lockOn = target.GetComponent<LockOn>();
        }
        SetCursorLocked(lockCursor);
    }

    void Update()
    {
        var kb = Keyboard.current;
        if (kb != null && kb.escapeKey.wasPressedThisFrame) SetCursorLocked(false);
        var mouse = Mouse.current;
        if (mouse != null && lockCursor && Cursor.lockState != CursorLockMode.Locked && mouse.leftButton.wasPressedThisFrame)
            SetCursorLocked(true);
    }

    void LateUpdate()
    {
        if (target == null) return;

        Vector3 pivotTarget = target.position + pivotOffset;
        smoothedPivot = Vector3.Lerp(smoothedPivot, pivotTarget, 1f - Mathf.Exp(-followSmooth * Time.unscaledDeltaTime));

        if (_lockOn != null && _lockOn.HasTarget)
        {
            // 락온 중에는 마우스 입력을 무시해야 보스가 시야에서 벗어나지 않는다
            Vector3 toTarget = _lockOn.TargetPoint - smoothedPivot;
            if (toTarget.x * toTarget.x + toTarget.z * toTarget.z > 0.0001f)
            {
                float desiredYaw = Mathf.Atan2(toTarget.x, toTarget.z) * Mathf.Rad2Deg;
                yaw = Mathf.LerpAngle(yaw, desiredYaw, 1f - Mathf.Exp(-_lockYawSmooth * Time.unscaledDeltaTime));
            }
            pitch = Mathf.Lerp(pitch, _lockPitch, 1f - Mathf.Exp(-_lockYawSmooth * Time.unscaledDeltaTime));
        }
        else if (Cursor.lockState == CursorLockMode.Locked && Mouse.current != null)
        {
            Vector2 d = Mouse.current.delta.ReadValue() * sensitivity;
            yaw += d.x;
            pitch = Mathf.Clamp(pitch - d.y, minPitch, maxPitch);
        }

        Quaternion rot = Quaternion.Euler(pitch, yaw, 0f);
        Vector3 dir = rot * Vector3.back;

        float dist = distance;
        if (Physics.SphereCast(smoothedPivot, collisionRadius, dir, out RaycastHit hit, distance, collisionMask, QueryTriggerInteraction.Ignore)
            && !hit.transform.IsChildOf(target))
            dist = Mathf.Max(0.8f, hit.distance);

        transform.SetPositionAndRotation(smoothedPivot + dir * dist + ShakeOffset, rot);
    }

    static void SetCursorLocked(bool locked)
    {
        Cursor.lockState = locked ? CursorLockMode.Locked : CursorLockMode.None;
        Cursor.visible = !locked;
    }
}
}
