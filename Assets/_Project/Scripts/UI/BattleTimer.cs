using BossRaid.Boss;
using BossRaid.Common;
using UnityEngine;

namespace BossRaid.UI
{
    // 실제로 싸운 시간만 잰다. 깨어나는 연출, 컷신, 일시정지는 빼야 컷신을 건너뛴 판과 본 판이 공평하다.
    public class BattleTimer : MonoBehaviour
    {
        [SerializeField] private GameManager _gameManager;
        [SerializeField] private BattleIntro _intro;
        // 컷신이 있는 보스만 연결한다.
        [SerializeField] private EmperorPhase _emperorPhase;
        [SerializeField] private KnightPhase _knightPhase;

        private bool _inCutscene;

        public float ElapsedSeconds { get; private set; }

        private void Awake()
        {
            // 에디터에서 도메인 리로드를 끄면 정적 값이 이전 판에서 넘어오므로 판마다 내린다.
            StageRecords.CheatUsed = false;
        }

        private void OnEnable()
        {
            if (_emperorPhase != null)
            {
                _emperorPhase.OnCutsceneStarted += HandleCutsceneStarted;
                _emperorPhase.OnCutsceneFinished += HandleCutsceneFinished;
            }
            if (_knightPhase != null)
            {
                _knightPhase.OnCutsceneStarted += HandleCutsceneStarted;
                _knightPhase.OnCutsceneFinished += HandleCutsceneFinished;
            }
        }

        private void OnDisable()
        {
            if (_emperorPhase != null)
            {
                _emperorPhase.OnCutsceneStarted -= HandleCutsceneStarted;
                _emperorPhase.OnCutsceneFinished -= HandleCutsceneFinished;
            }
            if (_knightPhase != null)
            {
                _knightPhase.OnCutsceneStarted -= HandleCutsceneStarted;
                _knightPhase.OnCutsceneFinished -= HandleCutsceneFinished;
            }
        }

        // 일시정지는 timeScale 0이고, 히트스톱은 잠깐 느려질 뿐이라 실제 시간으로 잰다.
        private void Update()
        {
            if (!_intro.IsFinished || _inCutscene || _gameManager.IsGameOver || Time.timeScale <= 0f) return;

            ElapsedSeconds += Time.unscaledDeltaTime;
        }

        private void HandleCutsceneStarted(bool canSkip)
        {
            _inCutscene = true;
        }

        private void HandleCutsceneFinished()
        {
            _inCutscene = false;
        }
    }
}
