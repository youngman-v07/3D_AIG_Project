using UnityEngine;
using BossRaid.Common;

namespace BossRaid.Boss
{
    public class BossSounds : MonoBehaviour
    {
        [SerializeField] private Health _health;
        [SerializeField] private BossPhase _bossPhase;
        [SerializeField] private KnightPhase _knightPhase;
        [SerializeField] private EmperorPhase _emperorPhase;
        [SerializeField, Min(0f)] private float _hurtCooldown = 0.15f;

        private float _lastHurtTime = float.NegativeInfinity;

        private void OnEnable()
        {
            if (_health != null)
            {
                _health.OnDamaged += HandleDamaged;
                _health.OnDeath += HandleDeath;
            }
            if (_bossPhase != null) _bossPhase.OnEnrageStarted += HandleEnrage;
            if (_knightPhase != null) _knightPhase.OnPhaseTwoStarted += HandlePhaseChange;
            if (_emperorPhase != null)
            {
                _emperorPhase.OnStageChanged += HandleStageChanged;
                _emperorPhase.OnBalconyJudgment += HandleBalconyJudgment;
            }
        }

        private void OnDisable()
        {
            if (_health != null)
            {
                _health.OnDamaged -= HandleDamaged;
                _health.OnDeath -= HandleDeath;
            }
            if (_bossPhase != null) _bossPhase.OnEnrageStarted -= HandleEnrage;
            if (_knightPhase != null) _knightPhase.OnPhaseTwoStarted -= HandlePhaseChange;
            if (_emperorPhase != null)
            {
                _emperorPhase.OnStageChanged -= HandleStageChanged;
                _emperorPhase.OnBalconyJudgment -= HandleBalconyJudgment;
            }
        }

        public void PlayTelegraph() => Play(SoundId.BossTelegraph);
        public void PlaySlam() => Play(SoundId.BossSlam);
        public void PlayRoar() => Play(SoundId.BossRoar);

        private void HandleDamaged(int amount, Vector3 hitPoint)
        {
            // 연타·다단 히트로 같은 소리가 겹쳐 뭉개지는 것을 막는다
            if (Time.time - _lastHurtTime < _hurtCooldown) return;

            _lastHurtTime = Time.time;
            Play(SoundId.BossHurt, hitPoint);
        }

        private void HandleDeath() => Play(SoundId.BossDeath);

        private void HandleEnrage(float duration) => HandlePhaseChange();

        private void HandleStageChanged(EmperorStage stage) => HandlePhaseChange();

        private void HandleBalconyJudgment(int count) => Play(SoundId.CrowdCheer);

        private void HandlePhaseChange()
        {
            Play(SoundId.BossPhaseChange);
            Play(SoundId.BossRoar);
        }

        private void Play(SoundId id) => Play(id, transform.position);

        private void Play(SoundId id, Vector3 position)
        {
            if (AudioManager.Instance == null) return;

            AudioManager.Instance.Play(id, position);
        }
    }
}
