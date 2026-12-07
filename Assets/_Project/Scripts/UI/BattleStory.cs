using System.Collections;
using BossRaid.Boss;
using BossRaid.Common;
using UnityEngine;

namespace BossRaid.UI
{
    // 보스 씬의 사건(전투 시작, 2페이즈, 컷신 단계, 처치, 패배)에 맞춰 대사를 튼다.
    // 보스 코드를 고치지 않으려고 이미 있는 이벤트만 듣는다. 연결하지 않은 항목은 건너뛴다.
    public class BattleStory : MonoBehaviour
    {
        [SerializeField] private StoryPlayer _story;
        [SerializeField] private GameManager _gameManager;
        [SerializeField] private Health _bossHealth;
        // 눈 깜빡임 연출이 끝나 꺼진 뒤에 첫 대사를 틀어야 연출 문구와 겹치지 않는다.
        [SerializeField] private GameObject _battleIntro;

        [Header("Golem (optional)")]
        [SerializeField] private BossPhase _golemPhase;

        [Header("Knight (optional)")]
        [SerializeField] private KnightPhase _knightPhase;
        [SerializeField] private WolfCompanion _wolf;

        [Header("Ending Cinematic (optional)")]
        // 있으면 처치 대사와 에필로그를 검은 화면 대신 카메라 연출 위의 자막으로 보여 준다.
        [SerializeField] private StoryCinematic _cinematic;
        [SerializeField] private CinematicShot[] _endingShots;

        [Header("Lines")]
        [SerializeField] private StoryLine[] _onBattleStart;
        [SerializeField] private StoryLine[] _onGolemCharge;
        [SerializeField] private StoryLine[] _onGolemEnrage;
        [SerializeField] private StoryLine[] _onWolfStagger;
        [SerializeField] private StoryLine[] _onKnightFalls;
        [SerializeField] private StoryLine[] _onOrb;
        [SerializeField] private StoryLine[] _onHowl;
        [SerializeField] private StoryLine[] _onPhaseTwo;
        [SerializeField] private StoryLine[] _onBossDeath;
        // 처치 대사가 끝난 뒤 검은 화면 나레이션으로 보여 준다. 비워 두면 없다.
        [SerializeField] private StoryLine[] _epilogue;
        [SerializeField] private StoryLine[] _onDefeat;

        private bool _wolfStaggerShown;
        private bool _ended;

        private void OnEnable()
        {
            if (_bossHealth != null) _bossHealth.OnDeath += HandleBossDeath;
            if (_gameManager != null) _gameManager.OnGameEnded += HandleGameEnded;
            if (_golemPhase != null)
            {
                _golemPhase.OnChargeStarted += HandleGolemCharge;
                _golemPhase.OnEnrageStarted += HandleGolemEnrage;
            }
            if (_knightPhase != null)
            {
                _knightPhase.OnStepStarted += HandleKnightStep;
                _knightPhase.OnPhaseTwoStarted += HandlePhaseTwo;
            }
            if (_wolf != null) _wolf.OnStaggerChanged += HandleWolfStagger;
        }

        private void OnDisable()
        {
            if (_bossHealth != null) _bossHealth.OnDeath -= HandleBossDeath;
            if (_gameManager != null) _gameManager.OnGameEnded -= HandleGameEnded;
            if (_golemPhase != null)
            {
                _golemPhase.OnChargeStarted -= HandleGolemCharge;
                _golemPhase.OnEnrageStarted -= HandleGolemEnrage;
            }
            if (_knightPhase != null)
            {
                _knightPhase.OnStepStarted -= HandleKnightStep;
                _knightPhase.OnPhaseTwoStarted -= HandlePhaseTwo;
            }
            if (_wolf != null) _wolf.OnStaggerChanged -= HandleWolfStagger;
        }

        private IEnumerator Start()
        {
            if (_battleIntro != null) yield return new WaitWhile(() => _battleIntro.activeInHierarchy);
            if (!_ended) Say(_onBattleStart);
        }

        private void HandleGolemCharge(float duration) => Say(_onGolemCharge);

        private void HandleGolemEnrage(float duration) => Say(_onGolemEnrage);

        private void HandlePhaseTwo() => Say(_onPhaseTwo);

        private void HandleKnightStep(CutsceneStep step, float duration)
        {
            switch (step)
            {
                case CutsceneStep.KnightFalls: Say(_onKnightFalls); break;
                case CutsceneStep.Orb: Say(_onOrb); break;
                case CutsceneStep.Howl: Say(_onHowl); break;
            }
        }

        // 기절할 때마다 같은 말을 하면 반복이 거슬려서 첫 기절에만 한다.
        private void HandleWolfStagger(bool staggered)
        {
            if (!staggered || _wolfStaggerShown) return;

            _wolfStaggerShown = true;
            Say(_onWolfStagger);
        }

        private void HandleBossDeath()
        {
            if (_ended) return;

            _ended = true;
            if (_cinematic != null && _endingShots != null && _endingShots.Length > 0)
            {
                _cinematic.Play(_endingShots);
                _story.Play(_onBossDeath, false, () => _story.Play(_epilogue, false, _cinematic.End));
                return;
            }

            _story.Play(_onBossDeath, false, () => _story.Play(_epilogue, true));
        }

        private void HandleGameEnded(bool won)
        {
            if (won || _ended) return;

            _ended = true;
            Say(_onDefeat);
        }

        private void Say(StoryLine[] lines)
        {
            if (_ended && lines != _onDefeat) return;

            _story.Play(lines, false);
        }
    }
}
