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

    float yaw;
    float pitch = 20f;
    Vector3 smoothedPivot;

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

        if (Cursor.lockState == CursorLockMode.Locked && Mouse.current != null)
        {
            Vector2 d = Mouse.current.delta.ReadValue() * sensitivity;
            yaw += d.x;
            pitch = Mathf.Clamp(pitch - d.y, minPitch, maxPitch);
        }

        Vector3 pivotTarget = target.position + pivotOffset;
        smoothedPivot = Vector3.Lerp(smoothedPivot, pivotTarget, 1f - Mathf.Exp(-followSmooth * Time.unscaledDeltaTime));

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
