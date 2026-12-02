using System;
using System.Collections;
using BossRaid.Common;
using BossRaid.Player;
using UnityEngine;
using UnityEngine.AI;

namespace BossRaid.Boss
{
    public enum CutsceneStep { KnightFalls, Orb, Emerge, Howl, TakeSword }

    // HP가 기준 이하가 되면 한 번, 기사를 검은 늑대로 바꾼다. 장면 순서와 몸·패턴 교체를 맡고,
    // 카메라·입력 차단·하늘은 이벤트를 구독한 UI 쪽이 맡는다.
    [RequireComponent(typeof(Health))]
    [RequireComponent(typeof(BossController))]
    [RequireComponent(typeof(NavMeshAgent))]
    public class KnightPhase : MonoBehaviour
    {
        // 기사가 쓰러질 자리까지 걸어가는 데 쓰는 첫 장면의 비율, 검이 꽂히는 시점.
        private const float WalkPortion = 0.4f;
        private const float SwordPlantAt = 0.7f;
        private const float OrbGrowPortion = 0.4f;
        private const float RingPortion = 0.6f;
        private const float RingStartRadius = 1f;
        private const float BlockedRatio = 0.5f;
        private const float PushDownSpeed = 10f;
        private const float WallSearchDistance = 200f;
        private const float MinSqrDistance = 0.0001f;

        // 같은 실행에서 한 번 본 컷신은 재도전 때 건너뛸 수 있다.
        private static bool _seen;

        [SerializeField] private GameManager _gameManager;
        [SerializeField] private Health _playerHealth;
        [SerializeField, Range(0f, 1f)] private float _phaseRatio = 0.5f;

        [Header("페이즈 구성")]
        [SerializeField] private BossPattern[] _phaseOnePatterns;
        [SerializeField] private BossPattern[] _phaseTwoPatterns;
        [SerializeField] private BossPattern _phaseTwoOpener;
        [SerializeField] private WolfCompanion _wolf;
        [SerializeField] private KnightWavePattern _wave;
        [SerializeField] private float _wolfFormRadius = 2f;
        [SerializeField] private float _wolfFormSpeed = 6f;
        [SerializeField] private float _wolfFormInterval = 2f;
        // 카메라와 조작이 돌아오자마자 맞지 않도록 첫 공격 전에 두는 틈.
        [SerializeField] private float _resumeDelay = 0.8f;

        [Header("몸")]
        [SerializeField] private Transform _knightBody;
        [SerializeField] private GameObject _knightSword;
        [SerializeField] private Transform _wolfFormBody;
        [SerializeField] private Transform _mouthSword;

        [Header("컷신 소품")]
        [SerializeField] private Transform _stuckSword;
        [SerializeField] private Transform _orb;
        [SerializeField] private GroundTelegraph _howlRing;

        [Header("컷신 값")]
        [SerializeField] private Vector3 _arenaCenter = Vector3.zero;
        [SerializeField] private float _fallTime = 1.5f;
        [SerializeField] private float _orbTime = 2f;
        [SerializeField] private float _emergeTime = 1.5f;
        [SerializeField] private float _howlTime = 2f;
        [SerializeField] private float _swordTime = 1.5f;
        // 검이 중앙 근처에 꽂히도록, 기사는 중앙에서 이만큼 떨어진 곳으로 옮겨 쓰러진다.
        [SerializeField] private float _fallSpotDistance = 3f;
        [SerializeField] private float _swordAheadDistance = 1.5f;
        [SerializeField] private Vector3 _fallenAngles = new Vector3(65f, 0f, 0f);
        [SerializeField] private float _fallenDrop = 0.7f;
        [SerializeField] private float _orbSize = 6f;
        // 바닥 높이에 중심을 두면 아래 절반이 묻혀 반구로 보인다.
        [SerializeField] private float _orbHeight;
        [SerializeField, Range(0f, 1f)] private float _absorbedScale = 0.15f;
        [SerializeField] private Vector3 _howlAngles = new Vector3(-25f, 0f, 0f);
        [SerializeField] private float _howlRingRadius = 40f;
        [SerializeField] private float _howlRingWidth = 2f;
        // 하울링이 보인 뒤에 밀려나야 원인이 읽힌다.
        [SerializeField, Range(0f, 1f)] private float _pushStartsAt = 0.25f;
        [SerializeField] private float _pushSpeed = 40f;
        [SerializeField] private float _wallMargin = 0.2f;
        [SerializeField] private LayerMask _wallMask;

        private Health _health;
        private BossController _controller;
        private NavMeshAgent _agent;
        private NavMeshAgent _wolfAgent;
        private PlayerController _playerController;
        private PlayerCombat _playerCombat;
        private CharacterController _playerBody;
        private Coroutine _routine;
        private bool _triggered;
        private bool _inCutscene;
        private bool _canSkip;
        private bool _skipRequested;
        private bool _pushDone;
        private Vector3 _pushDirection;
        private Vector3 _knightBodyRestPosition, _wolfBodyRestScale;
        private Quaternion _knightBodyRestRotation, _wolfBodyRestRotation;

        public event Action<bool> OnCutsceneStarted;
        public event Action<CutsceneStep, float> OnStepStarted;
        public event Action OnCutsceneFinished;
        public event Action OnPhaseTwoStarted;

        private void Awake()
        {
            _health = GetComponent<Health>();
            _controller = GetComponent<BossController>();
            _agent = GetComponent<NavMeshAgent>();
            _wolfAgent = _wolf.GetComponent<NavMeshAgent>();
            _playerController = _playerHealth.GetComponent<PlayerController>();
            _playerCombat = _playerHealth.GetComponent<PlayerCombat>();
            _playerBody = _playerHealth.GetComponent<CharacterController>();

            _knightBodyRestPosition = _knightBody.localPosition;
            _knightBodyRestRotation = _knightBody.localRotation;
            _wolfBodyRestScale = _wolfFormBody.localScale;
            _wolfBodyRestRotation = _wolfFormBody.localRotation;

            _wolfFormBody.gameObject.SetActive(false);
            _mouthSword.gameObject.SetActive(false);
            _stuckSword.gameObject.SetActive(false);
            _orb.gameObject.SetActive(false);
        }

        private void OnEnable()
        {
            _health.OnDamaged += HandleDamaged;
            _health.OnDeath += Abort;
            _gameManager.OnGameEnded += HandleGameEnded;
        }

        private void OnDisable()
        {
            _health.OnDamaged -= HandleDamaged;
            _health.OnDeath -= Abort;
            _gameManager.OnGameEnded -= HandleGameEnded;
        }

        // 컨트롤러가 Awake에서 모든 패턴을 담으므로, 그 뒤에 1페이즈 목록으로 바꾼다.
        private void Start()
        {
            _controller.SetPatterns(_phaseOnePatterns);
        }

        public void RequestSkip()
        {
            if (_inCutscene && _canSkip) _skipRequested = true;
        }

        private void HandleDamaged(int amount, Vector3 hitPoint)
        {
            // 한 번에 죽는 타격은 전환하지 않는다. Health는 OnDamaged를 IsDead보다 먼저 부른다.
            if (_triggered || _health.Current <= 0 || _health.Current > _health.Max * _phaseRatio) return;

            _triggered = true;
            _health.SetInvincible(true);
            _routine = StartCoroutine(Transition());
        }

        private IEnumerator Transition()
        {
            _controller.Hold();
            _wolf.StandDown();
            // 예고를 본 플레이어가 억울하지 않게, 진행 중인 공격은 끝까지 보여 준다.
            while (!_controller.IsHolding || !_wolf.IsIdle) yield return null;
            // 구르는 도중에 조작을 끄면 몸이 기울어진 채 컷신이 진행되므로 구르기가 끝나길 기다린다.
            while (_playerController.IsDodging) yield return null;

            _playerCombat.CancelAttack();
            _playerHealth.SetInvincible(true);
            _wave.ClearProjectiles();

            _inCutscene = true;
            _skipRequested = false;
            _canSkip = _seen;
            OnCutsceneStarted?.Invoke(_canSkip);

            yield return KnightFalls();
            yield return GatherIntoOrb();
            yield return Emerge();
            yield return Howl();
            yield return TakeSword();

            if (_skipRequested)
            {
                PlacePlayerAtWall();
                // 하늘처럼 장면에 맞춰 바뀌는 쪽이 건너뛰어도 같은 끝 상태가 되도록 알린다.
                OnStepStarted?.Invoke(CutsceneStep.Emerge, 0f);
            }
            ApplyWolfForm();
            FinishCutscene();
            _seen = true;
            _controller.SetPatterns(_phaseTwoPatterns, _phaseTwoOpener);
            _controller.SetPatternInterval(_wolfFormInterval);
            OnPhaseTwoStarted?.Invoke();

            yield return new WaitForSeconds(_resumeDelay);
            _health.SetInvincible(false);
            _controller.Resume();
            _routine = null;
        }

        private IEnumerator Step(CutsceneStep step, float duration, Action<float> animate)
        {
            if (_skipRequested) yield break;

            OnStepStarted?.Invoke(step, duration);
            float elapsed = 0f;
            while (elapsed < duration && !_skipRequested)
            {
                elapsed += Time.deltaTime;
                animate(Mathf.Clamp01(elapsed / duration));
                yield return null;
            }
        }

        private IEnumerator KnightFalls()
        {
            Vector3 start = _agent.nextPosition;
            Vector3 fromCenter = Flat(start - _arenaCenter, transform.forward);
            Vector3 spot = AgentMotion.OnNavMesh(_arenaCenter + fromCenter * _fallSpotDistance, _fallSpotDistance, start);
            Vector3 swordSpot = spot - fromCenter * _swordAheadDistance;
            transform.rotation = Quaternion.LookRotation(-fromCenter);

            return Step(CutsceneStep.KnightFalls, _fallTime, t =>
            {
                _agent.Warp(Vector3.Lerp(start, spot, t / WalkPortion));
                float fall = Mathf.InverseLerp(WalkPortion, 1f, t);
                _knightBody.localRotation = _knightBodyRestRotation * Quaternion.Euler(_fallenAngles * fall);
                _knightBody.localPosition = _knightBodyRestPosition + Vector3.down * (_fallenDrop * fall);
                if (t >= SwordPlantAt && !_stuckSword.gameObject.activeSelf)
                {
                    _knightSword.SetActive(false);
                    _stuckSword.position = new Vector3(swordSpot.x, _stuckSword.position.y, swordSpot.z);
                    _stuckSword.gameObject.SetActive(true);
                }
            });
        }

        private IEnumerator GatherIntoOrb()
        {
            Vector3 orbPoint = _arenaCenter + Vector3.up * _orbHeight;
            _orb.position = orbPoint;
            _orb.localScale = Vector3.zero;
            bool started = false;
            Vector3 wolfStart = Vector3.zero, wolfScale = Vector3.one, knightStart = Vector3.zero, knightScale = Vector3.one;

            return Step(CutsceneStep.Orb, _orbTime, t =>
            {
                if (!started)
                {
                    started = true;
                    _orb.gameObject.SetActive(true);
                    _wolfAgent.enabled = false;
                    wolfStart = _wolf.transform.position;
                    wolfScale = _wolf.transform.localScale;
                    knightStart = _knightBody.position;
                    knightScale = _knightBody.localScale;
                }

                _orb.localScale = Vector3.one * (_orbSize * Mathf.Clamp01(t / OrbGrowPortion));
                float pull = Mathf.InverseLerp(OrbGrowPortion, 1f, t);
                _wolf.transform.position = Vector3.Lerp(wolfStart, orbPoint, pull * pull);
                _wolf.transform.localScale = wolfScale * Mathf.Lerp(1f, _absorbedScale, pull);
                _knightBody.position = Vector3.Lerp(knightStart, orbPoint, pull * pull);
                _knightBody.localScale = knightScale * Mathf.Lerp(1f, _absorbedScale, pull);
            });
        }

        private IEnumerator Emerge()
        {
            bool started = false;

            return Step(CutsceneStep.Emerge, _emergeTime, t =>
            {
                if (!started)
                {
                    started = true;
                    _wolf.Vanish();
                    _knightBody.gameObject.SetActive(false);
                    MoveToCenter();
                    _wolfFormBody.gameObject.SetActive(true);
                }

                _orb.localScale = Vector3.one * (_orbSize * (1f - t));
                _wolfFormBody.localScale = _wolfBodyRestScale * t;
            });
        }

        private IEnumerator Howl()
        {
            bool started = false;
            float previous = 0f;

            return Step(CutsceneStep.Howl, _howlTime, t =>
            {
                if (!started)
                {
                    started = true;
                    _orb.gameObject.SetActive(false);
                    _wolfFormBody.localScale = _wolfBodyRestScale;
                    _pushDone = false;
                    _pushDirection = Flat(_playerBody.transform.position - _arenaCenter, transform.forward);
                }

                float delta = t - previous;
                previous = t;
                _wolfFormBody.localRotation = _wolfBodyRestRotation * Quaternion.Euler(_howlAngles * Mathf.Sin(t * Mathf.PI));

                if (t < _pushStartsAt) return;

                float ring = Mathf.InverseLerp(_pushStartsAt, _pushStartsAt + RingPortion, t);
                if (ring < 1f) _howlRing.ShowRing(_arenaCenter, Mathf.Lerp(RingStartRadius, _howlRingRadius, ring), _howlRingWidth);
                else _howlRing.Hide();

                if (delta > 0f) Push(delta * _howlTime);
            });
        }

        private IEnumerator TakeSword()
        {
            bool started = false;
            Vector3 from = Vector3.zero;
            Quaternion fromRotation = Quaternion.identity;

            return Step(CutsceneStep.TakeSword, _swordTime, t =>
            {
                if (!started)
                {
                    started = true;
                    _howlRing.Hide();
                    _wolfFormBody.localRotation = _wolfBodyRestRotation;
                    from = _stuckSword.position;
                    fromRotation = _stuckSword.rotation;
                }

                float move = Mathf.SmoothStep(0f, 1f, t);
                _stuckSword.SetPositionAndRotation(
                    Vector3.Lerp(from, _mouthSword.position, move),
                    Quaternion.Slerp(fromRotation, _mouthSword.rotation, move));
            });
        }

        // 데미지 없이 위치만 옮긴다. 벽이나 장애물에 막히면 멈춘다.
        private void Push(float deltaTime)
        {
            if (_pushDone) return;

            float step = _pushSpeed * deltaTime;
            Vector3 before = _playerBody.transform.position;
            CollisionFlags flags = _playerBody.Move(_pushDirection * step + Vector3.down * (PushDownSpeed * deltaTime));
            Vector3 moved = _playerBody.transform.position - before;
            moved.y = 0f;
            // 스치기만 해도 Sides가 서므로, 실제로 거의 못 움직였을 때만 막힌 것으로 본다.
            if ((flags & CollisionFlags.Sides) != 0 && moved.magnitude < step * BlockedRatio) _pushDone = true;
        }

        private void PlacePlayerAtWall()
        {
            Transform player = _playerBody.transform;
            Vector3 position = player.position;
            Vector3 direction = Flat(position - _arenaCenter, transform.forward);
            Vector3 from = new Vector3(_arenaCenter.x, position.y, _arenaCenter.z);
            if (!Physics.SphereCast(from, _playerBody.radius, direction, out RaycastHit hit, WallSearchDistance,
                    _wallMask, QueryTriggerInteraction.Ignore)) return;

            // CharacterController가 켜져 있으면 위치를 직접 바꿔도 되돌아간다.
            _playerBody.enabled = false;
            player.SetPositionAndRotation(from + direction * Mathf.Max(0f, hit.distance - _wallMargin),
                Quaternion.LookRotation(-direction));
            _playerBody.enabled = true;
        }

        private void MoveToCenter()
        {
            _agent.Warp(AgentMotion.OnNavMesh(_arenaCenter, _fallSpotDistance, _agent.nextPosition));
            transform.rotation = Quaternion.LookRotation(Flat(_playerBody.transform.position - transform.position, transform.forward));
        }

        // 컷신을 끝까지 봤든 건너뛰었든 같은 상태에서 2페이즈가 시작되도록 한곳에서 정한다.
        private void ApplyWolfForm()
        {
            _wolf.Vanish();
            _knightBody.gameObject.SetActive(false);
            _orb.gameObject.SetActive(false);
            _howlRing.Hide();
            _stuckSword.gameObject.SetActive(false);
            MoveToCenter();
            _wolfFormBody.gameObject.SetActive(true);
            _wolfFormBody.localScale = _wolfBodyRestScale;
            _wolfFormBody.localRotation = _wolfBodyRestRotation;
            _mouthSword.gameObject.SetActive(true);
            _agent.radius = _wolfFormRadius;
            _agent.speed = _wolfFormSpeed;
        }

        private void FinishCutscene()
        {
            _inCutscene = false;
            _playerHealth.SetInvincible(false);
            OnCutsceneFinished?.Invoke();
        }

        private void HandleGameEnded(bool won)
        {
            Abort();
        }

        private void Abort()
        {
            if (_routine == null) return;

            StopCoroutine(_routine);
            _routine = null;
            _howlRing.Hide();
            _orb.gameObject.SetActive(false);
            if (_inCutscene) FinishCutscene();
        }

        private static Vector3 Flat(Vector3 value, Vector3 fallback)
        {
            value.y = 0f;
            return value.sqrMagnitude > MinSqrDistance ? value.normalized : fallback;
        }
    }
}
