using System.Collections;
using BossRaid.Common;
using UnityEngine;
using UnityEngine.AI;

namespace BossRaid.Boss
{
    [RequireComponent(typeof(NavMeshAgent))]
    [RequireComponent(typeof(Health))]
    public class BossController : MonoBehaviour
    {
        private enum BossState { Idle, Chase, Telegraph, Attack, Recover, Dead, Stopped }

        [SerializeField] private Transform _target;
        [SerializeField] private GameManager _gameManager;
        [SerializeField] private float _detectionRange = 20f;
        [SerializeField] private float _patternInterval = 3f;
        // 같은 패턴이 이 횟수만큼 연달아 나오면 다음에는 다른 패턴만 고른다. 1이면 같은 패턴이 연속으로 나오지 않는다.
        [SerializeField, Min(1)] private int _maxSameInRow = 1;

        // 인스펙터에서 현재 상태를 확인하기 위해 직렬화한다.
        [SerializeField] private BossState _state = BossState.Idle;

        private NavMeshAgent _agent;
        private Health _health;
        private BossPattern[] _patterns;
        private BossPattern _nextPattern;
        private BossPattern _currentPattern;
        private float _nextAttackTime;
        private Coroutine _attackRoutine;
        private int _lastPatternIndex = -1;
        private int _sameInRow;

        private void Awake()
        {
            _agent = GetComponent<NavMeshAgent>();
            _health = GetComponent<Health>();
            _patterns = GetComponents<BossPattern>();
        }

        private void OnEnable()
        {
            _health.OnDeath += HandleDeath;
            _gameManager.OnGameEnded += HandleGameEnded;
        }

        private void OnDisable()
        {
            _health.OnDeath -= HandleDeath;
            _gameManager.OnGameEnded -= HandleGameEnded;
        }

        private void Update()
        {
            switch (_state)
            {
                case BossState.Idle:
                    if (FlatDistanceToTarget() <= _detectionRange) _state = BossState.Chase;
                    break;

                case BossState.Chase:
                {
                    _agent.SetDestination(_target.position);
                    // 다음 패턴을 먼저 정해 두어야 그 패턴의 사거리까지만 다가간다.
                    if (_nextPattern == null) _nextPattern = PickRandomPattern();

                    // 간격이 끝나길 기다리는 동안 계속 걸으면 플레이어를 뚫고 지나가므로 사거리 안에서는 멈춰 선다.
                    bool inRange = FlatDistanceToTarget() <= _nextPattern.AttackRange;
                    _agent.isStopped = inRange;
                    if (inRange)
                    {
                        // isStopped만으로는 감속하며 미끄러지므로 속도를 즉시 0으로 만든다.
                        _agent.velocity = Vector3.zero;
                        if (Time.time >= _nextAttackTime)
                        {
                            _attackRoutine = StartCoroutine(AttackRoutine(_nextPattern));
                        }
                    }
                    break;
                }
            }
        }

        // 예고와 공격은 패턴 내부에서 이어지므로 컨트롤러는 패턴이 끝나길 기다렸다가 빈틈만 센다.
        private IEnumerator AttackRoutine(BossPattern pattern)
        {
            _state = BossState.Attack;
            _nextPattern = null;
            _currentPattern = pattern;
            yield return pattern.Execute(_target);
            _currentPattern = null;

            // 간격은 패턴이 끝난 시점부터 센다. 빈틈(Recover)도 이 시간에 포함된다.
            _nextAttackTime = Time.time + _patternInterval;
            _state = BossState.Recover;
            yield return new WaitForSeconds(pattern.RecoverTime);

            _state = BossState.Chase;
        }

        private BossPattern PickRandomPattern()
        {
            int index;
            if (_lastPatternIndex >= 0 && _sameInRow >= _maxSameInRow && _patterns.Length > 1)
            {
                // 직전 패턴을 뺀 나머지 중에서 고르기 위해, 범위를 하나 줄여 뽑고 직전 번호 이상이면 하나 밀어낸다.
                index = Random.Range(0, _patterns.Length - 1);
                if (index >= _lastPatternIndex) index++;
            }
            else
            {
                index = Random.Range(0, _patterns.Length);
            }

            _sameInRow = index == _lastPatternIndex ? _sameInRow + 1 : 1;
            _lastPatternIndex = index;
            return _patterns[index];
        }

        private void HandleDeath()
        {
            Halt(BossState.Dead);
        }

        // 보스가 죽어서 끝난 경우에도 불리므로, 이미 멈춘 상태(Dead)를 Stopped로 덮어쓰지 않는다.
        private void HandleGameEnded(bool won)
        {
            if (_state == BossState.Dead || _state == BossState.Stopped) return;

            Halt(BossState.Stopped);
        }

        private void Halt(BossState state)
        {
            if (_attackRoutine != null) StopCoroutine(_attackRoutine);
            if (_currentPattern != null) _currentPattern.Cancel();
            _currentPattern = null;

            _state = state;
            _agent.isStopped = true;
            _agent.velocity = Vector3.zero;
        }

#if UNITY_EDITOR
        // 테스트 중 인식 범위를 바닥에 어두운 원으로 보여 주기 위한 용도. 빌드에는 포함되지 않는다.
        private void OnDrawGizmos()
        {
            UnityEditor.Handles.color = new Color(0f, 0f, 0f, 0.25f);
            Vector3 center = new Vector3(transform.position.x, 0.02f, transform.position.z);
            UnityEditor.Handles.DrawSolidDisc(center, Vector3.up, _detectionRange);
        }
#endif

        // 보스와 플레이어의 피벗 높이가 달라 y를 빼고 잰다.
        private float FlatDistanceToTarget()
        {
            Vector3 offset = _target.position - transform.position;
            offset.y = 0f;
            return offset.magnitude;
        }
    }
}
