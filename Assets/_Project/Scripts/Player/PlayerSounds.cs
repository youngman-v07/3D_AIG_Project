using UnityEngine;
using BossRaid.Common;

namespace BossRaid.Player
{
    public class PlayerSounds : MonoBehaviour
    {
        [SerializeField] private PlayerCombat _combat;
        [SerializeField] private PlayerController _controller;
        [SerializeField] private PlayerFlask _flask;
        [SerializeField] private Health _health;
        [SerializeField, Min(0f)] private float _hurtCooldown = 0.15f;

        private float _lastHurtTime = float.NegativeInfinity;

        private void OnEnable()
        {
            if (_combat != null)
            {
                _combat.OnAttackStarted += HandleAttackStarted;
                _combat.OnHit += HandleHit;
            }
            if (_controller != null) _controller.OnDodgeStarted += HandleDodgeStarted;
            if (_flask != null) _flask.OnDrinkStarted += HandleDrinkStarted;
            if (_health != null)
            {
                _health.OnDamaged += HandleDamaged;
                _health.OnDeath += HandleDeath;
            }
        }

        private void OnDisable()
        {
            if (_combat != null)
            {
                _combat.OnAttackStarted -= HandleAttackStarted;
                _combat.OnHit -= HandleHit;
            }
            if (_controller != null) _controller.OnDodgeStarted -= HandleDodgeStarted;
            if (_flask != null) _flask.OnDrinkStarted -= HandleDrinkStarted;
            if (_health != null)
            {
                _health.OnDamaged -= HandleDamaged;
                _health.OnDeath -= HandleDeath;
            }
        }

        private void HandleAttackStarted(PlayerCombat.AttackData data, int comboIndex) => Play(SoundId.PlayerSwing, transform.position);

        private void HandleHit(PlayerCombat.AttackData data, IDamageable target)
        {
            // 소리는 맞은 쪽에서 나야 거리감이 맞는다
            Vector3 position = target is Component component ? component.transform.position : transform.position;
            Play(SoundId.PlayerHit, position);
        }

        private void HandleDodgeStarted(float duration) => Play(SoundId.PlayerDodge, transform.position);

        private void HandleDrinkStarted(float duration) => Play(SoundId.PlayerFlask, transform.position);

        private void HandleDamaged(int amount, Vector3 hitPoint)
        {
            // Health는 OnDamaged를 IsDead 세팅보다 먼저 부르므로 Current로 치명타를 걸러 사망음과 겹치지 않게 한다
            if (_health.IsDead || _health.Current <= 0) return;
            // 다단 히트로 같은 소리가 겹쳐 뭉개지는 것을 막는다
            if (Time.time - _lastHurtTime < _hurtCooldown) return;

            _lastHurtTime = Time.time;
            Play(SoundId.PlayerHurt, hitPoint);
        }

        private void HandleDeath() => Play(SoundId.PlayerDeath, transform.position);

        private void Play(SoundId id, Vector3 position)
        {
            if (AudioManager.Instance == null) return;

            AudioManager.Instance.Play(id, position);
        }
    }
}
