using UnityEngine;
using UnityEngine.InputSystem;
using BossRaid.Common;

namespace BossRaid.Player
{
    public class LockOn : MonoBehaviour
    {
        [SerializeField] private string _targetLayerName = "Boss";
        [SerializeField] private float _acquireDistance = 30f;
        // 획득 거리보다 넓게 잡아야 경계에서 락이 깜빡이지 않는다
        [SerializeField] private float _releaseDistance = 40f;
        [SerializeField] private int _candidateBufferSize = 16;

        private Health _selfHealth;
        private Transform _cameraTransform;
        private Collider[] _candidates;
        private int _targetMask;

        private Health _targetHealth;
        private Collider _targetCollider;

        public bool HasTarget => _targetCollider != null;
        // 보스가 거대해서 루트 위치는 발밑이다. 콜라이더 중심을 조준해야 카메라가 자연스럽다.
        public Vector3 TargetPoint => _targetCollider != null ? _targetCollider.bounds.center : transform.position;

        private void Awake()
        {
            _selfHealth = GetComponent<Health>();
            _candidates = new Collider[_candidateBufferSize];
            _targetMask = LayerMask.GetMask(_targetLayerName);
            if (Camera.main != null) _cameraTransform = Camera.main.transform;
        }

        private void Update()
        {
            if (_selfHealth != null && _selfHealth.IsDead)
            {
                Release();
                return;
            }

            if (HasTarget && IsOutOfRange()) Release();

            var mouse = Mouse.current;
            if (mouse == null || Cursor.lockState != CursorLockMode.Locked) return;
            if (!mouse.middleButton.wasPressedThisFrame) return;

            if (HasTarget) Release();
            else TryAcquire();
        }

        private void OnDisable()
        {
            Release();
        }

        private bool IsOutOfRange()
        {
            return (TargetPoint - transform.position).sqrMagnitude > _releaseDistance * _releaseDistance;
        }

        // 입력 시점에만 호출되므로 GetComponentInParent 비용은 프레임 단위로 반복되지 않는다
        private void TryAcquire()
        {
            if (_targetMask == 0 || _cameraTransform == null) return;

            int count = Physics.OverlapSphereNonAlloc(transform.position, _acquireDistance, _candidates, _targetMask, QueryTriggerInteraction.Collide);

            Collider best = null;
            Health bestHealth = null;
            float bestAngle = float.MaxValue;

            for (int i = 0; i < count; i++)
            {
                Collider candidate = _candidates[i];
                if (candidate.transform.IsChildOf(transform)) continue;

                Health health = candidate.GetComponentInParent<Health>();
                if (health == null || health.IsDead) continue;

                // 화면 중앙에 가까운 대상을 우선해야 의도한 대상이 잡힌다
                Vector3 toCandidate = candidate.bounds.center - _cameraTransform.position;
                float angle = Vector3.Angle(_cameraTransform.forward, toCandidate);
                if (angle >= bestAngle) continue;

                best = candidate;
                bestHealth = health;
                bestAngle = angle;
            }

            if (best == null) return;

            _targetCollider = best;
            _targetHealth = bestHealth;
            _targetHealth.OnDeath += HandleTargetDeath;
        }

        private void HandleTargetDeath()
        {
            Release();
        }

        private void Release()
        {
            if (_targetHealth != null) _targetHealth.OnDeath -= HandleTargetDeath;
            _targetHealth = null;
            _targetCollider = null;
        }
    }
}
