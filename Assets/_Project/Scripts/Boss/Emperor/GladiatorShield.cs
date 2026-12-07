using BossRaid.Common;
using UnityEngine;

namespace BossRaid.Boss
{
    // Health의 TakeDamage는 가로챌 수 없고 HitArea는 같은 오브젝트의 어느 IDamageable이 잡힐지 정할 수 없어서,
    // 정면 피격은 받은 직후 같은 양을 되돌려 무효로 만든다. (OnDamaged 안에서는 아직 사망 처리 전이라 되돌리면 죽지 않는다.)
    [RequireComponent(typeof(Health))]
    public class GladiatorShield : MonoBehaviour
    {
        private const float MinSqrDistance = 0.0001f;

        [SerializeField, Range(0f, 360f)] private float _blockAngle = 120f;

        [SerializeField] private ParticleSystem _blockSpark;
        [SerializeField, Min(0f)] private float _feedbackCooldown = 0.1f;

        private Health _health;
        private int _lastCurrent;
        private float _nextFeedbackTime;

        private void Awake()
        {
            _health = GetComponent<Health>();
        }

        private void OnEnable()
        {
            _lastCurrent = _health.Current;
            _health.OnDamaged += HandleDamaged;
            _health.OnHealed += HandleHealed;
        }

        private void OnDisable()
        {
            _health.OnDamaged -= HandleDamaged;
            _health.OnHealed -= HandleHealed;
        }

        public bool IsFront(Vector3 hitPoint)
        {
            Vector3 flat = hitPoint - transform.position;
            flat.y = 0f;
            // 몸 안쪽 한가운데는 방향이 정해지지 않으므로 막지 않는다.
            if (flat.sqrMagnitude < MinSqrDistance) return false;

            return Vector3.Angle(transform.forward, flat) <= _blockAngle * 0.5f;
        }

        // 체력이 0에서 잘리므로 amount 전부가 아니라 실제로 깎인 만큼만 되돌려야 초과 회복이 없다.
        // Health가 OnDamaged 뒤에 IsDead를 세팅하는 순서에 기대므로, 방패병 프리팹은 피격 무적 시간을 0으로 둔다.
        private void HandleDamaged(int amount, Vector3 hitPoint)
        {
            int lost = _lastCurrent - _health.Current;
            if (lost > 0 && IsFront(hitPoint))
            {
                _health.Heal(lost);
                PlayBlockFeedback(hitPoint);
            }
            _lastCurrent = _health.Current;
        }

        // 정면 피격이 무효가 되면 무적처럼 보이므로 막혔다는 신호를 주되, 연타에서 소리가 겹쳐 뭉개지지 않게 간격을 둔다.
        private void PlayBlockFeedback(Vector3 hitPoint)
        {
            if (Time.time < _nextFeedbackTime) return;
            _nextFeedbackTime = Time.time + _feedbackCooldown;

            if (_blockSpark != null)
            {
                _blockSpark.transform.position = hitPoint;
                _blockSpark.Play();
            }
            if (AudioManager.Instance != null) AudioManager.Instance.Play(SoundId.ShieldBlock, hitPoint);
        }

        private void HandleHealed(int amount)
        {
            _lastCurrent = _health.Current;
        }
    }
}
