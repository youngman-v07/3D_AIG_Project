using UnityEngine;
using BossRaid.Common;

namespace BossRaid.Boss
{
    public class BossMusic : MonoBehaviour
    {
        [SerializeField] private Health _health;
        [SerializeField] private BossPhase _bossPhase;
        [SerializeField] private KnightPhase _knightPhase;
        [SerializeField] private EmperorPhase _emperorPhase;
        [SerializeField] private MusicId _battleMusic;
        [SerializeField, Min(0f)] private float _deathFadeSeconds = 1.5f;

        // 다른 컴포넌트의 Awake가 끝나 MusicPlayer.Instance가 잡힌 뒤에 재생하려고 Start를 쓴다
        private void Start()
        {
            PlayBattle(false);
        }

        private void OnEnable()
        {
            if (_health != null) _health.OnDeath += HandleDeath;
            if (_bossPhase != null) _bossPhase.OnEnrageStarted += HandleEnrage;
            if (_knightPhase != null) _knightPhase.OnPhaseTwoStarted += HandlePhaseChange;
            if (_emperorPhase != null) _emperorPhase.OnStageChanged += HandleStageChanged;
        }

        private void OnDisable()
        {
            if (_health != null) _health.OnDeath -= HandleDeath;
            if (_bossPhase != null) _bossPhase.OnEnrageStarted -= HandleEnrage;
            if (_knightPhase != null) _knightPhase.OnPhaseTwoStarted -= HandlePhaseChange;
            if (_emperorPhase != null) _emperorPhase.OnStageChanged -= HandleStageChanged;
        }

        public void PlayVictory() => PlayStinger(MusicId.Victory);

        public void PlayDefeat() => PlayStinger(MusicId.Defeat);

        private void HandleEnrage(float duration) => HandlePhaseChange();

        private void HandleStageChanged(EmperorStage stage) => HandlePhaseChange();

        private void HandlePhaseChange() => PlayBattle(true);

        private void HandleDeath()
        {
            if (MusicPlayer.Instance == null) return;

            MusicPlayer.Instance.Stop(_deathFadeSeconds);
        }

        private void PlayBattle(bool intense)
        {
            if (MusicPlayer.Instance == null) return;

            MusicPlayer.Instance.Play(_battleMusic, intense);
        }

        private void PlayStinger(MusicId id)
        {
            if (MusicPlayer.Instance == null) return;

            MusicPlayer.Instance.Play(id);
        }
    }
}
