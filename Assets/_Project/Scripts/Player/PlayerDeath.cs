using System.Collections;
using UnityEngine;
using BossRaid.Common;

namespace BossRaid.Player
{
    [RequireComponent(typeof(Health), typeof(CharacterController), typeof(PlayerController))]
    public class PlayerDeath : MonoBehaviour
    {
        [SerializeField, Range(0.05f, 1f)] private float _slowMotionScale = 0.3f;
        // 실제 시간 기준이어야 timeScale이 낮아도 정해진 시간 뒤에 풀린다
        [SerializeField] private float _slowMotionRealtime = 0.9f;
        [SerializeField] private float _collapseDuration = 0.6f;
        // 누운 상태에서 피벗이 바닥에 파묻히지 않을 높이(캡슐 반지름)
        [SerializeField] private float _lyingPivotHeight = 0.5f;
        [SerializeField] private float _fallAngle = 90f;
        // 사망 애니메이션이 있는 모델은 몸을 눕히면 클립과 겹쳐서 끈다
        [SerializeField] private bool _collapseProcedurally = true;

        private Health _health;
        private CharacterController _characterController;
        private PlayerController _controller;
        private bool _timeScaleChanged;

        private void Awake()
        {
            _health = GetComponent<Health>();
            _characterController = GetComponent<CharacterController>();
            _controller = GetComponent<PlayerController>();
        }

        private void OnEnable()
        {
            _health.OnDeath += HandleDeath;
        }

        private void OnDisable()
        {
            _health.OnDeath -= HandleDeath;
            if (_timeScaleChanged) Time.timeScale = 1f;
        }

        private void HandleDeath()
        {
            StartCoroutine(SlowMotionRoutine());
            if (_collapseProcedurally) StartCoroutine(CollapseRoutine());
        }

        private IEnumerator SlowMotionRoutine()
        {
            _timeScaleChanged = true;
            Time.timeScale = _slowMotionScale;
            yield return new WaitForSecondsRealtime(_slowMotionRealtime);
            Time.timeScale = 1f;
            _timeScaleChanged = false;
        }

        private IEnumerator CollapseRoutine()
        {
            Vector3 startPosition = transform.position;
            Quaternion startRotation = transform.rotation;
            float footY = _characterController.bounds.min.y;
            float pivotToFoot = startPosition.y - footY;

            Vector3 flatForward = transform.forward;
            flatForward.y = 0f;
            flatForward = flatForward.sqrMagnitude > 0.0001f ? flatForward.normalized : Vector3.forward;

            Vector3 endPosition = startPosition - flatForward * pivotToFoot;
            endPosition.y = footY + _lyingPivotHeight;
            Quaternion endRotation = Quaternion.AngleAxis(-_fallAngle, transform.right) * startRotation;

            // 컨트롤러가 남아 있으면 쓰러지는 위치를 캡슐 충돌이 다시 밀어 올린다
            _controller.enabled = false;
            _characterController.enabled = false;

            float elapsed = 0f;
            while (elapsed < _collapseDuration)
            {
                elapsed += Time.deltaTime;
                float t = Mathf.Clamp01(elapsed / _collapseDuration);
                // 가속하며 넘어져야 무게감이 생긴다
                float eased = t * t;
                transform.SetPositionAndRotation(
                    Vector3.Lerp(startPosition, endPosition, eased),
                    Quaternion.Slerp(startRotation, endRotation, eased));
                yield return null;
            }

            transform.SetPositionAndRotation(endPosition, endRotation);
        }
    }
}
