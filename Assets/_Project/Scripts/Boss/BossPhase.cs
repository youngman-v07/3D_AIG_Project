using System;
using System.Collections;
using BossRaid.Common;
using UnityEngine;
using UnityEngine.AI;

namespace BossRaid.Boss
{
    // HP가 기준 아래로 내려가면 한 번만 소환 페이즈로 들어간다: 무적 → 소환 → 미니언 전멸 시 무적 해제.
    // 보스의 공격 선택은 BossController가 그대로 맡고, 여기서는 순서와 미니언 관리만 한다.
    [RequireComponent(typeof(BossController))]
    [RequireComponent(typeof(Health))]
    [RequireComponent(typeof(BossMotion))]
    public class BossPhase : MonoBehaviour
    {
        [SerializeField] private Transform _target;
        [SerializeField] private GameManager _gameManager;
        [SerializeField] private RockThrowPattern _rockThrow;
        [SerializeField, Range(0f, 1f)] private float _summonThreshold = 0.5f;
        [SerializeField] private float _summonPatternInterval = 6f;
        // 소환 직전 웅크린 채 떨며 기를 모으는 시간. 무슨 일이 일어날지 플레이어가 알아챌 틈을 준다.
        [SerializeField] private float _chargeTime = 1.5f;
        // 기를 다 모은 순간의 떨림 폭(m). 0에서 이 값까지 점점 커진다.
        [SerializeField] private float _chargeTrembleAmplitude = 0.08f;
        // Roar 클립 길이. 포효하는 동안 발광이 붉게 물들고, 끝나면 다시 공격한다.
        [SerializeField] private float _roarTime = 1.5f;
        // Summon 클립 길이. 두 팔로 바닥을 내려친 뒤에 미니언이 솟아야 원인과 결과가 읽힌다.
        [SerializeField] private float _summonMotionTime = 2f;
        // 근접 3, 원거리 2처럼 소환할 순서대로 넣는다. 같은 프리팹을 여러 번 넣으면 그만큼 나온다.
        [SerializeField] private MinionController[] _summonList;
        [SerializeField] private float _spawnRadiusMin = 8f;
        [SerializeField] private float _spawnRadiusMax = 10f;
        // 고른 지점에서 이 거리 안의 NavMesh 위 지점을 찾는다. 벽 바깥처럼 NavMesh가 없는 곳을 피하기 위함이다.
        [SerializeField] private float _spawnSampleDistance = 2f;
        [SerializeField, Min(1)] private int _maxSpawnAttempts = 10;
        [SerializeField] private float _riseTime = 0.5f;
        [SerializeField] private float _riseDepth = 1.5f;

        private BossController _controller;
        private Health _health;
        private BossMotion _motion;
        // 소환과 광폭화 순서 중 지금 돌고 있는 것. 게임이 끝나면 끊는다.
        private Coroutine _phaseRoutine;
        private bool _summoning;
        private bool _triggered;
        private int _aliveCount;
        // NavMesh 지점을 못 찾아 목록보다 적게 나올 수 있어 실제로 소환한 수를 따로 센다.
        private int _spawnedCount;

        public bool IsShielded { get; private set; }

        public event Action OnShieldStarted;
        public event Action OnShieldEnded;
        // 발광 연출이 쓴다. 인자는 연출 길이(초).
        public event Action<float> OnChargeStarted;
        public event Action<float> OnEnrageStarted;
        // 빛줄기가 새 미니언과 보스를 잇는 데 쓴다.
        public event Action<MinionController> OnMinionSpawned;
        // HP 바의 남은 미니언 표시(●●●○○)가 쓴다. (남은 수, 소환한 수)
        public event Action<int, int> OnMinionCountChanged;

        private void Awake()
        {
            _controller = GetComponent<BossController>();
            _health = GetComponent<Health>();
            _motion = GetComponent<BossMotion>();
        }

        private void OnEnable()
        {
            _health.OnDamaged += HandleDamaged;
            _gameManager.OnGameEnded += HandleGameEnded;
            _controller.OnAttackFinished += HandleAttackFinished;
        }

        private void OnDisable()
        {
            _health.OnDamaged -= HandleDamaged;
            _gameManager.OnGameEnded -= HandleGameEnded;
            _controller.OnAttackFinished -= HandleAttackFinished;
        }

        private void HandleDamaged(int amount, Vector3 hitPoint)
        {
            if (_triggered || _health.IsDead) return;
            if (_health.Current > _health.Max * _summonThreshold) return;

            _triggered = true;
            _phaseRoutine = StartCoroutine(SummonRoutine());
        }

        private IEnumerator SummonRoutine()
        {
            _summoning = true;
            // 무적을 먼저 켜야, 진행 중인 공격이 끝나길 기다리는 동안 HP가 더 깎이지 않는다.
            _health.SetInvincible(true);
            IsShielded = true;
            OnShieldStarted?.Invoke();

            _controller.Hold();
            while (!_controller.IsHolding) yield return null;

            _motion.Play(MotionClipId.Crouch, 0f);
            OnChargeStarted?.Invoke(_chargeTime);
            float elapsed = 0f;
            while (elapsed < _chargeTime)
            {
                elapsed += Time.deltaTime;
                _motion.SetTremble(_chargeTrembleAmplitude * Mathf.Clamp01(elapsed / _chargeTime));
                yield return null;
            }
            _motion.SetTremble(0f);

            _motion.Play(MotionClipId.Summon, 0f);
            yield return new WaitForSeconds(_summonMotionTime);

            SpawnMinions();
            _motion.Play(MotionClipId.Crouch, 0f);
            _summoning = false;
            _phaseRoutine = null;

            // 하나도 못 놓았으면 미니언 전멸과 같다. 무적인 채로 멈춰 있으면 진행이 막힌다.
            if (_aliveCount == 0)
            {
                EndShield();
                yield break;
            }
            _controller.RunStationary(_rockThrow, _summonPatternInterval);
        }

        private void SpawnMinions()
        {
            int spawned = 0;
            for (int i = 0; i < _summonList.Length; i++)
            {
                if (!TryFindSpawnPoint(out Vector3 point)) continue;

                MinionController minion = Instantiate(_summonList[i], point, Quaternion.LookRotation(FlatDirectionTo(point)));
                minion.Init(_target, _gameManager);
                minion.OnDied += HandleMinionDied;
                spawned++;
                StartCoroutine(RiseRoutine(minion));
                OnMinionSpawned?.Invoke(minion);
            }

            _spawnedCount = spawned;
            _aliveCount = spawned;
            OnMinionCountChanged?.Invoke(_aliveCount, _spawnedCount);
        }

        private bool TryFindSpawnPoint(out Vector3 point)
        {
            for (int attempt = 0; attempt < _maxSpawnAttempts; attempt++)
            {
                float angle = UnityEngine.Random.Range(0f, 360f);
                float radius = UnityEngine.Random.Range(_spawnRadiusMin, _spawnRadiusMax);
                Vector3 candidate = transform.position + Quaternion.Euler(0f, angle, 0f) * Vector3.forward * radius;
                if (NavMesh.SamplePosition(candidate, out NavMeshHit hit, _spawnSampleDistance, NavMesh.AllAreas))
                {
                    point = hit.position;
                    return true;
                }
            }
            point = Vector3.zero;
            return false;
        }

        // 몸을 땅 밑에서 끌어올려 솟는 것처럼 보이게 한다. 에이전트는 NavMesh 위에 두고 baseOffset만 바꾼다.
        // 솟는 동안 맞아 죽으면 MinionController가 꺼져 있어 사망 처리가 안 되므로 그동안은 무적이다.
        private IEnumerator RiseRoutine(MinionController minion)
        {
            NavMeshAgent agent = minion.GetComponent<NavMeshAgent>();
            Health health = minion.GetComponent<Health>();
            float restOffset = agent.baseOffset;
            minion.enabled = false;
            health.SetInvincible(true);

            float elapsed = 0f;
            while (elapsed < _riseTime)
            {
                elapsed += Time.deltaTime;
                agent.baseOffset = restOffset - _riseDepth * (1f - Mathf.Clamp01(elapsed / _riseTime));
                yield return null;
            }

            agent.baseOffset = restOffset;
            health.SetInvincible(false);
            minion.enabled = true;
        }

        private void HandleMinionDied(MinionController minion)
        {
            minion.OnDied -= HandleMinionDied;
            _aliveCount--;
            OnMinionCountChanged?.Invoke(_aliveCount, _spawnedCount);
            if (_aliveCount == 0) EndShield();
        }

        private void EndShield()
        {
            _health.SetInvincible(false);
            IsShielded = false;
            OnShieldEnded?.Invoke();
            _phaseRoutine = StartCoroutine(EnrageRoutine());
        }

        private IEnumerator EnrageRoutine()
        {
            // 바위를 던지는 중이었다면 끝까지 던지게 둔 뒤 포효한다. 모션이 중간에 끊기지 않게 하기 위함이다.
            _controller.Hold();
            while (!_controller.IsHolding) yield return null;

            _motion.Play(MotionClipId.Roar, 0f);
            OnEnrageStarted?.Invoke(_roarTime);
            yield return new WaitForSeconds(_roarTime);

            _phaseRoutine = null;
            _controller.Resume();
        }

        // 바위를 던진 뒤 모션이 기본 자세로 돌아가므로, 소환 중이면 다시 웅크린다.
        private void HandleAttackFinished()
        {
            if (IsShielded && !_summoning) _motion.Play(MotionClipId.Crouch, 0f);
        }

        // 소환·포효 도중 플레이어가 죽으면 그 뒤 순서(미니언 생성, 공격 재개)가 이어지지 않도록 끊는다. 미니언은 스스로 멈춘다.
        private void HandleGameEnded(bool won)
        {
            if (_phaseRoutine != null) StopCoroutine(_phaseRoutine);
            _phaseRoutine = null;
            _motion.SetTremble(0f);
        }

        private Vector3 FlatDirectionTo(Vector3 point)
        {
            Vector3 direction = point - transform.position;
            direction.y = 0f;
            // 바깥을 보고 솟아야 보스를 감싸며 퍼져 나가는 느낌이 난다.
            return direction.sqrMagnitude > 0f ? direction : Vector3.forward;
        }
    }
}
