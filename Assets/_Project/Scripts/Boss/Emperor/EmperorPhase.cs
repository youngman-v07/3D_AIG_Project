using System;
using System.Collections;
using BossRaid.Common;
using BossRaid.Player;
using UnityEngine;
using UnityEngine.AI;
using UnityEngine.Events;

namespace BossRaid.Boss
{
    public enum EmperorStage { Rounds, Emperor, Desperation }

    // 컷신 4종. 재도전 때 건너뛸 수 있는지를 컷신마다 따로 기억한다.
    public enum EmperorCutscene { Entrance, PhaseTwo, PhaseThree, Death }

    // 장면 순서는 Boss가 정하고, 카메라 대신 조작 차단·관중·횃불은 UI가 이 값을 보고 맞춘다.
    public enum EmperorCutsceneStep { Walk, Sit, Clap, Jump, Shockwave, DrawSword, CrownGrab, Roar, Darkness, Kneel, CrownRoll, Dust, Relight }

    // 황제의 단계 전환만 맡는다. 1페이즈 무적, 1→2 전환, 발코니 심판 두 번, 3페이즈 진입의 순서를 정하고,
    // 연출과 심판 패턴 자체는 이벤트를 구독하거나 연결된 패턴이 맡는다.
    [RequireComponent(typeof(Health))]
    [RequireComponent(typeof(BossController))]
    [RequireComponent(typeof(NavMeshAgent))]
    public class EmperorPhase : MonoBehaviour
    {
        private enum Boundary { BalconyFirst, BalconySecond, Desperation, Done }

        private const float MinSqrDistance = 0.0001f;
        // 정확히 최소 거리에 놓으면 부동소수 오차로 가까워지므로 살짝 바깥에 둔다.
        private const float LandingMargin = 1.05f;
        private const float FullTurn = 360f;
        private const float ParabolaScale = 4f;

        // 같은 실행에서 한 번 본 컷신은 재도전 때 건너뛸 수 있다.
        private static readonly bool[] _seen = new bool[4];

        [SerializeField] private GameManager _gameManager;
        [SerializeField] private RoundDirector _roundDirector;
        [SerializeField] private Transform _target;
        [SerializeField] private Health _playerHealth;

        [Header("페이즈 구성")]
        [SerializeField] private BossPattern[] _phaseTwoPatterns;
        [SerializeField] private float _patternInterval = 2.5f;
        // 비워 두면 심판을 건너뛰고 이벤트만 나간다.
        [SerializeField] private BalconyJudgmentPattern _balconyJudgment;
        // 비워 두면 3페이즈에서도 2페이즈 패턴을 그대로 쓴다.
        [SerializeField] private DesperationPattern _desperation;

        [Header("컷신 장소")]
        [SerializeField] private Transform _boxSeat;
        [SerializeField] private Transform _boxJump;
        [SerializeField] private Transform _arenaCenter;
        // 앉기·무릎 꿇기처럼 몸 모델만 낮출 때 쓰는 자식. 비워 두면 자세 연출은 건너뛴다.
        [SerializeField] private Transform _body;
        // 사망 때 굴러가는 왕관 소품. 비워 두면 굴리지 않는다.
        [SerializeField] private Transform _crown;
        [SerializeField] private GroundTelegraph _shockwaveRing;

        [Header("컷신 값")]
        // BattleIntro가 눈을 뜨는 동안은 보이지 않으므로 그 길이만큼 기다린 뒤 입장한다.
        [SerializeField, Min(0f)] private float _entranceDelay = 5f;
        // 1페이즈 동안 황제 체력이 이 비율만큼 깎여 2페이즈가 4페이즈처럼 느껴지지 않게 한다.
        [SerializeField, Range(0f, 0.5f)] private float _roundsDrainRatio = 0.2f;
        [SerializeField, Min(0f)] private float _sitDrop = 0.5f;
        [SerializeField, Min(0f)] private float _clapTime = 2f;
        [SerializeField, Min(0f)] private float _jumpTime = 1.2f;
        [SerializeField, Min(0f)] private float _jumpHeight = 8f;
        [SerializeField, Min(0f)] private float _shockwaveTime = 1.3f;
        [SerializeField, Min(0f)] private float _shockwaveRadius = 40f;
        [SerializeField, Min(0f)] private float _shockwaveStartRadius = 1f;
        [SerializeField, Min(0f)] private float _shockwaveWidth = 2f;
        [SerializeField, Min(0f)] private float _drawTime = 1.5f;
        [SerializeField, Min(0f)] private float _crownGrabTime = 1f;
        [SerializeField, Min(0f)] private float _roarTime = 1f;
        [SerializeField, Min(0f)] private float _darknessTime = 1f;
        [SerializeField, Min(0f)] private float _kneelTime = 1.5f;
        [SerializeField] private float _kneelDrop = 1f;
        [SerializeField] private Vector3 _kneelAngles = new Vector3(25f, 0f, 0f);
        [SerializeField, Min(0f)] private float _crownRollTime = 2f;
        [SerializeField, Min(0f)] private float _crownRollDistance = 6f;
        [SerializeField, Min(0f)] private float _crownStartHeight = 3f;
        [SerializeField, Min(0f)] private float _crownRestHeight = 0.2f;
        [SerializeField] private float _crownSpinDegrees = 1080f;
        [SerializeField, Min(0f)] private float _dustTime = 1.5f;
        [SerializeField, Min(0f)] private float _relightTime = 1f;
        // 카메라와 조작이 돌아오자마자 맞지 않도록 첫 공격 전에 두는 틈.
        [SerializeField, Min(0f)] private float _resumeDelay = 0.8f;
        [SerializeField, Min(0f)] private float _minPlayerDistance = 4f;
        [SerializeField, Min(0.1f)] private float _navSearchRadius = 3f;

        // 연출은 에셋이 정해진 뒤 씬에서 연결한다.
        [Header("컷신 훅")]
        [SerializeField] private UnityEvent _onSwordDraw;
        [SerializeField] private UnityEvent _onCrownGrab;
        [SerializeField] private UnityEvent _onRoar;
        [SerializeField] private UnityEvent _onCrownDrop;
        [SerializeField] private UnityEvent _onGoldDust;
        [SerializeField] private UnityEvent _onGatesOpen;

        [Header("경계")]
        [SerializeField, Range(0f, 1f)] private float _firstBalconyRatio = 0.75f;
        [SerializeField, Range(0f, 1f)] private float _secondBalconyRatio = 0.45f;
        [SerializeField, Range(0.05f, 0.10f)] private float _desperationRatio = 0.10f;

        private Health _health;
        private BossController _controller;
        private NavMeshAgent _agent;
        private PlayerController _playerController;
        private PlayerCombat _playerCombat;
        private Coroutine _routine;
        private Boundary _next = Boundary.BalconyFirst;
        private bool _inCutscene;
        private bool _canSkip;
        private bool _skipRequested;
        // 황제석은 NavMesh 밖이라, 에이전트는 켠 채 위치 갱신만 끊고 몸을 직접 옮긴다.
        private bool _agentDetached;
        private Vector3 _bodyRestPosition;
        private Quaternion _bodyRestRotation;
        private Vector3 _crownFrom, _crownDirection;

        public EmperorStage Stage { get; private set; } = EmperorStage.Rounds;

        public event Action<EmperorStage> OnStageChanged;
        public event Action<int> OnBalconyJudgment;
        public event Action<bool> OnCutsceneStarted;
        public event Action<EmperorCutsceneStep, float> OnStepStarted;
        public event Action OnCutsceneFinished;

        private void Awake()
        {
            _health = GetComponent<Health>();
            _controller = GetComponent<BossController>();
            _agent = GetComponent<NavMeshAgent>();
            _playerController = _playerHealth.GetComponent<PlayerController>();
            _playerCombat = _playerHealth.GetComponent<PlayerCombat>();

            if (_body != null)
            {
                _bodyRestPosition = _body.localPosition;
                _bodyRestRotation = _body.localRotation;
            }
            if (_crown != null) _crown.gameObject.SetActive(false);
        }

        private void OnEnable()
        {
            _health.OnDamaged += HandleDamaged;
            _health.OnDeath += HandleDeath;
            _gameManager.OnGameEnded += HandleGameEnded;
            _roundDirector.OnAllRoundsCleared += HandleAllRoundsCleared;
            _roundDirector.OnRoundStarted += HandleRoundStarted;
        }

        private void OnDisable()
        {
            _health.OnDamaged -= HandleDamaged;
            _health.OnDeath -= HandleDeath;
            _gameManager.OnGameEnded -= HandleGameEnded;
            _roundDirector.OnAllRoundsCleared -= HandleAllRoundsCleared;
            _roundDirector.OnRoundStarted -= HandleRoundStarted;
        }

        // Health.Awake가 체력을 채운 뒤에 무적을 건다. 1페이즈의 황제는 발코니에서 지켜보기만 하므로 컨트롤러를 멈춰 둔다.
        private void Start()
        {
            _health.SetInvincible(true);
            _controller.Hold();
            _routine = StartCoroutine(EntranceRoutine());
        }

        public void RequestSkip()
        {
            if (_inCutscene && _canSkip) _skipRequested = true;
        }

        // 라운드를 하나 넘길 때마다 같은 만큼 깎아, 마지막 라운드가 끝나면 정해 둔 비율만큼 줄어 있게 한다.
        private void HandleRoundStarted(int round, int total)
        {
            DrainForClearedRounds(round - 1, total);
        }

        private void DrainForClearedRounds(int cleared, int total)
        {
            if (Stage != EmperorStage.Rounds || total <= 0) return;

            int target = Mathf.RoundToInt(_health.Max * (1f - _roundsDrainRatio * cleared / total));
            int amount = _health.Current - target;
            if (amount <= 0) return;

            // 무적이면 TakeDamage가 무시되므로 이 순간만 풀어 체력과 HP 바가 같은 경로로 줄게 한다.
            _health.SetInvincible(false);
            _health.TakeDamage(amount, transform.position);
            _health.SetInvincible(true);
        }

        private void HandleAllRoundsCleared()
        {
            if (Stage != EmperorStage.Rounds || _routine != null) return;

            DrainForClearedRounds(_roundDirector.RoundCount, _roundDirector.RoundCount);

            _routine = StartCoroutine(TransitionToEmperor());
        }

        private void HandleDamaged(int amount, Vector3 hitPoint)
        {
            CheckBoundary();
        }

        // 한 번에 여러 경계를 넘어도 가장 높은 미발동 경계 하나만 시작하고, 끝난 뒤 다시 확인한다.
        // 한 번에 죽는 타격은 전환하지 않는다. Health는 OnDamaged를 IsDead보다 먼저 부른다.
        private void CheckBoundary()
        {
            if (Stage == EmperorStage.Rounds || _routine != null || _health.Current <= 0) return;

            switch (_next)
            {
                case Boundary.BalconyFirst:
                    if (IsBelow(_firstBalconyRatio)) _routine = StartCoroutine(BalconyRoutine(1, Boundary.BalconySecond));
                    break;
                case Boundary.BalconySecond:
                    if (IsBelow(_secondBalconyRatio)) _routine = StartCoroutine(BalconyRoutine(2, Boundary.Desperation));
                    break;
                case Boundary.Desperation:
                    if (IsBelow(_desperationRatio)) _routine = StartCoroutine(DesperationRoutine());
                    break;
            }
        }

        private bool IsBelow(float ratio)
        {
            return _health.Current <= _health.Max * ratio;
        }

        // 등장 컷신은 없다. 바로 황제석에 앉은 채로 두고, 눈 뜨는 연출이 끝난 뒤 라운드를 시작한다.
        private IEnumerator EntranceRoutine()
        {
            DetachAgent();
            if (_boxSeat != null) transform.SetPositionAndRotation(_boxSeat.position, _boxSeat.rotation);
            PoseBody(_sitDrop, Vector3.zero);
            yield return new WaitForSeconds(_entranceDelay);

            _routine = null;
            _roundDirector.Begin();
        }

        private IEnumerator TransitionToEmperor()
        {
            _controller.Hold();
            while (!_controller.IsHolding) yield return null;

            // 1→2 전환은 처음 보는 판에서도 건너뛸 수 있다.
            yield return BeginCutscene(true);

            Vector3 jumpFrom = _boxJump != null ? _boxJump.position : transform.position;
            Vector3 landing = PickLanding();
            Vector3 faceDirection = Flat(landing - jumpFrom, transform.forward);
            yield return Step(EmperorCutsceneStep.Clap, _clapTime, t => PoseBody(_sitDrop * (1f - t), Vector3.zero));
            yield return Step(EmperorCutsceneStep.Jump, _jumpTime, t =>
            {
                transform.rotation = Quaternion.LookRotation(faceDirection);
                Vector3 position = Vector3.Lerp(jumpFrom, landing, t);
                // 포물선: t=0.5에서 최대 높이가 되도록 4t(1-t)를 쓴다.
                position.y += _jumpHeight * ParabolaScale * t * (1f - t);
                transform.position = position;
            });
            yield return Step(EmperorCutsceneStep.Shockwave, _shockwaveTime, t =>
            {
                if (_shockwaveRing == null) return;
                if (t >= 1f) _shockwaveRing.Hide();
                else _shockwaveRing.ShowRing(landing, Mathf.Lerp(_shockwaveStartRadius, _shockwaveRadius, t), _shockwaveWidth);
            });
            yield return Step(EmperorCutsceneStep.DrawSword, _drawTime, t => { }, _onSwordDraw);

            // 끝까지 봤든 건너뛰었든 같은 자리·자세로 끝나도록 한곳에서 정한다.
            PoseBody(0f, Vector3.zero);
            if (_shockwaveRing != null) _shockwaveRing.Hide();
            ReattachAgent(landing);
            if (_target != null) transform.rotation = Quaternion.LookRotation(Flat(_target.position - transform.position, transform.forward));

            _seen[(int)EmperorCutscene.PhaseTwo] = true;
            EndCutscene();

            _controller.SetPatterns(_phaseTwoPatterns);
            _controller.SetPatternInterval(_patternInterval);
            Stage = EmperorStage.Emperor;
            OnStageChanged?.Invoke(Stage);
            yield return new WaitForSeconds(_resumeDelay);
            _health.SetInvincible(false);
            _controller.Resume();

            _routine = null;
            // 컷신 중에는 무적이라 쌓인 경계는 없지만, 순서를 한곳으로 모으려고 같은 확인을 거친다.
            CheckBoundary();
        }

        private IEnumerator BalconyRoutine(int index, Boundary after)
        {
            _next = after;
            // 진행 중이던 공격이 끝나길 기다리는 동안 맞는 일을 막으려고 Hold 대기보다 먼저 무적을 건다.
            // 황제가 사라져 있는 동안 맞으면 빈틈 없는 일방적인 타격이 되므로 심판이 끝날 때까지 무적이다.
            _health.SetInvincible(true);
            _controller.Hold();
            while (!_controller.IsHolding) yield return null;

            OnBalconyJudgment?.Invoke(index);
            if (_balconyJudgment != null) yield return _balconyJudgment.Perform(_target);

            _health.SetInvincible(false);
            _controller.Resume();

            _routine = null;
            CheckBoundary();
        }

        private IEnumerator DesperationRoutine()
        {
            _next = Boundary.Done;
            // 진행 중이던 공격이 끝나길 기다리는 동안 맞는 일을 막으려고 Hold 대기보다 먼저 무적을 건다.
            _health.SetInvincible(true);
            _controller.Hold();
            while (!_controller.IsHolding) yield return null;

            Stage = EmperorStage.Desperation;
            OnStageChanged?.Invoke(Stage);

            // 무적은 이 전환 동안만 유지한다.
            yield return BeginCutscene(_seen[(int)EmperorCutscene.PhaseThree]);
            yield return Step(EmperorCutsceneStep.CrownGrab, _crownGrabTime, t => { }, _onCrownGrab);
            yield return Step(EmperorCutsceneStep.Roar, _roarTime, t => { }, _onRoar);
            yield return Step(EmperorCutsceneStep.Darkness, _darknessTime, t => { });
            _seen[(int)EmperorCutscene.PhaseThree] = true;
            EndCutscene();
            yield return new WaitForSeconds(_resumeDelay);

            _health.SetInvincible(false);
            // 발악 순환은 컨트롤러를 스스로 재개하고 멈추며, 사망·게임 종료로 Abort될 때까지 끝나지 않는다.
            if (_desperation != null) yield return _desperation.Cycle(_target);
            _controller.Resume();

            _routine = null;
        }

        private IEnumerator DeathRoutine()
        {
            yield return BeginCutscene(_seen[(int)EmperorCutscene.Death]);

            PrepareCrown();
            yield return Step(EmperorCutsceneStep.Kneel, _kneelTime, t => PoseBody(_kneelDrop * t, _kneelAngles * t));
            yield return Step(EmperorCutsceneStep.CrownRoll, _crownRollTime, RollCrown, _onCrownDrop);
            yield return Step(EmperorCutsceneStep.Dust, _dustTime, t => { }, _onGoldDust);
            yield return Step(EmperorCutsceneStep.Relight, _relightTime, t => { }, _onGatesOpen);

            _seen[(int)EmperorCutscene.Death] = true;
            EndCutscene();
            _routine = null;
        }

        // 구르는 도중에 조작을 끄면 몸이 기울어진 채 컷신이 진행되므로 구르기가 끝나길 기다린 뒤 막는다.
        private IEnumerator BeginCutscene(bool canSkip)
        {
            while (_playerController.IsDodging) yield return null;

            _playerCombat.CancelAttack();
            _playerHealth.SetInvincible(true);
            _inCutscene = true;
            _skipRequested = false;
            _canSkip = canSkip;
            OnCutsceneStarted?.Invoke(canSkip);
        }

        private void EndCutscene()
        {
            _inCutscene = false;
            _playerHealth.SetInvincible(false);
            OnCutsceneFinished?.Invoke();
        }

        // 건너뛰어도 장면의 끝 상태는 적용된다. 길이 0으로 다시 알려 UI도 끝 상태로 맞추게 한다.
        private IEnumerator Step(EmperorCutsceneStep step, float duration, Action<float> animate, UnityEvent hook = null)
        {
            bool skipped = _skipRequested;
            OnStepStarted?.Invoke(step, skipped ? 0f : duration);
            if (hook != null) hook.Invoke();

            float elapsed = 0f;
            while (!skipped && elapsed < duration)
            {
                if (_skipRequested)
                {
                    skipped = true;
                    OnStepStarted?.Invoke(step, 0f);
                    break;
                }
                elapsed += Time.deltaTime;
                animate(duration > 0f ? Mathf.Clamp01(elapsed / duration) : 1f);
                yield return null;
            }
            animate(1f);
        }

        private void PoseBody(float drop, Vector3 angles)
        {
            if (_body == null) return;

            _body.localPosition = _bodyRestPosition + Vector3.down * drop;
            _body.localRotation = _bodyRestRotation * Quaternion.Euler(angles);
        }

        private void PrepareCrown()
        {
            if (_crown == null) return;

            _crownFrom = transform.position + Vector3.up * _crownStartHeight;
            _crownDirection = Flat(transform.forward, Vector3.forward);
            _crown.position = _crownFrom;
            _crown.gameObject.SetActive(true);
        }

        // 위에서 떨어져 바닥에 닿은 뒤 굴러가며 멈춘다.
        private void RollCrown(float t)
        {
            if (_crown == null) return;

            float ease = 1f - (1f - t) * (1f - t);
            Vector3 position = _crownFrom + _crownDirection * (_crownRollDistance * ease);
            position.y = Mathf.Lerp(_crownFrom.y, transform.position.y + _crownRestHeight, ease);
            _crown.position = position;
            _crown.rotation = Quaternion.AngleAxis(_crownSpinDegrees * ease % FullTurn, Vector3.Cross(Vector3.up, _crownDirection));
        }

        private void DetachAgent()
        {
            if (_boxSeat == null) return;

            _agentDetached = true;
            _agent.updatePosition = false;
        }

        private void ReattachAgent(Vector3 position)
        {
            if (!_agentDetached) return;

            _agentDetached = false;
            _agent.updatePosition = true;
            transform.position = position;
            if (NavMesh.SamplePosition(position, out NavMeshHit hit, _navSearchRadius, NavMesh.AllAreas)) _agent.Warp(hit.position);
        }

        // 아레나 중앙에 내려앉되, 플레이어가 가까우면 최소 거리만큼 중앙 쪽으로 떨어진 자리에 내려앉는다.
        private Vector3 PickLanding()
        {
            Vector3 landing = _arenaCenter != null ? _arenaCenter.position : transform.position;
            if (_target != null)
            {
                Vector3 offset = landing - _target.position;
                offset.y = 0f;
                if (offset.magnitude < _minPlayerDistance)
                {
                    landing = _target.position + Flat(offset, transform.forward) * (_minPlayerDistance * LandingMargin);
                }
            }
            if (NavMesh.SamplePosition(landing, out NavMeshHit hit, _navSearchRadius, NavMesh.AllAreas)) landing = hit.position;
            return landing;
        }

        private static Vector3 Flat(Vector3 value, Vector3 fallback)
        {
            value.y = 0f;
            return value.sqrMagnitude > MinSqrDistance ? value.normalized : fallback;
        }

        private void HandleGameEnded(bool won)
        {
            Abort();
        }

        // 사망 컷신은 다른 연출이 끊긴 뒤에 시작한다.
        private void HandleDeath()
        {
            Abort();
            _routine = StartCoroutine(DeathRoutine());
        }

        private void Abort()
        {
            if (_routine == null) return;

            StopCoroutine(_routine);
            _routine = null;
            if (_balconyJudgment != null) _balconyJudgment.Cancel();
            if (_desperation != null) _desperation.Cancel();
            if (_shockwaveRing != null) _shockwaveRing.Hide();
            // 컷신·전환 연출 중에 끊기면 풀어 줄 코드가 더는 돌지 않으므로 무적과 에이전트를 여기서 되돌린다.
            _health.SetInvincible(false);
            ReattachAgent(transform.position);
            if (_inCutscene) EndCutscene();
        }
    }
}
