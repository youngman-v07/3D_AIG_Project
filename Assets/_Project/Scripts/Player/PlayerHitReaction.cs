using UnityEngine;
using BossRaid.Common;

namespace BossRaid.Player
{
    [RequireComponent(typeof(PlayerController), typeof(Health))]
    public class PlayerHitReaction : MonoBehaviour
    {
        [SerializeField] private float _knockbackDistance = 1.5f;
        [SerializeField] private float _staggerDuration = 0.35f;

        private Health _health;
        private PlayerController _controller;
        private PlayerCombat _combat;

        private void Awake()
        {
            _health = GetComponent<Health>();
            _controller = GetComponent<PlayerController>();
            _combat = GetComponent<PlayerCombat>();
        }

        private void OnEnable()
        {
            _health.OnDamaged += HandleDamaged;
        }

        private void OnDisable()
        {
            _health.OnDamaged -= HandleDamaged;
        }

        private void HandleDamaged(int amount, Vector3 hitPoint)
        {
            // hitPoint는 맞은 쪽 표면이라 플레이어 위치에서 빼면 가해자 반대 방향이 나온다
            Vector3 away = transform.position - hitPoint;
            away.y = 0f;
            if (away.sqrMagnitude < 0.0001f) away = -transform.forward;

            if (_combat != null) _combat.CancelAttack();
            _controller.ApplyHitReaction(away, _knockbackDistance, _staggerDuration);
        }
    }
}
