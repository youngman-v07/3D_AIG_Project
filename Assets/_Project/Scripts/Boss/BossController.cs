using System;
using System.Collections;
using System.Collections.Generic;
using BossRaid.Common;
using UnityEngine;
using UnityEngine.AI;

namespace BossRaid.Boss
{
    [RequireComponent(typeof(NavMeshAgent))]
    [RequireComponent(typeof(Health))]
    public class BossController : MonoBehaviour
    {
        private enum BossState { Idle, Chase, Telegraph, Attack, Recover, Dead, Stopped, Hold, Stationary }

        [SerializeField] private Transform _target;
        [SerializeField] private GameManager _gameManager;
        [SerializeField] private float _detectionRange = 20f;
        [SerializeField] private float _patternInterval = 3f;
        // 같은 패턴이 이 횟수만큼 연달아 나오면 다음에는 다른 패턴만 고른다. 1이면 같은 패턴이 연속으로 나오지 않는다.
        [SerializeField, Min(1)] private int _maxSameInRow = 1;
        // 휴식 중 돌아다닐 때, 지금 위치보다 이 각도만큼 앞선 지점을 향해 플레이어 주위를 돈다.
        [SerializeField] private float _roamLeadAngle = 35f;
        [SerializeField, Min(0.1f)] private float _roamNavSearchRadius = 2f;

        // 인스펙터에서 현재 상태를 확인하기 위해 직렬화한다.
        [SerializeField] private BossState _state = BossState.Idle;

        private NavMeshAgent _agent;
        private Health _health;
        private BossPattern[] _patterns;
        private BossPattern _nextPattern;
        // 페이즈를 바꾼 직후 첫 공격을 고정할 때 쓴다.
        private BossPattern _forcedPattern;
        private BossPattern _currentPattern;
        private float _nextAttackTime;
        private Coroutine _attackRoutine;
        private int _lastPatternIndex = -1;
        private int _sameInRow;
        // 고를 때마다 새로 만들지 않도록 후보 목록을 재사용한다.
        private readonly List<int> _candidates = new List<int>();
        // BossPhase가 소환 중 행동을 바꿀 때 쓰는 값. _stationaryPattern이 있으면 제자리 모드다.
        private bool _holdRequested;
        private BossPattern _stationaryPattern;
        private float _stationaryInterval;
        // 몰아치기와 긴 휴식. 최대 횟수가 0이면 쓰지 않는다.
        private int _burstMin;
        private int _burstMax;
        private float _restStandTime;
        private float _restRoamTime;
        private float _roamRadius;
        private float _roamDirection = 1f;
        private int _attacksUntilRest;

        // 소환 중 웅크린 자세처럼, 공격 모션이 끝난 뒤 다른 자세로 되돌려야 하는 쪽이 듣는다.
        public event Action OnAttackFinished;

        public bool IsHolding => _state == BossState.Hold;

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
                    float distance = FlatDistanceToTarget();
                    // 다가가는 사이 플레이어가 최소 거리 안으로 들어오면, 그 패턴은 어색하므로 다시 고른다.
                    if (_forcedPattern != null) _nextPattern = _forcedPattern;
                    else if (_nextPattern == null || !_nextPattern.IsAvailable || distance < _nextPattern.MinRange)
                        _nextPattern = PickRandomPattern(distance);

                    // 쓸 수 있는 패턴이 하나도 없으면 생길 때까지 따라가기만 한다.
                    if (_nextPattern == null)
                    {
                        _agent.isStopped = false;
                        break;
                    }

                    // 간격이 끝나길 기다리는 동안 계속 걸으면 플레이어를 뚫고 지나가므로 사거리 안에서는 멈춰 선다.
                    bool inRange = distance <= _nextPattern.AttackRange;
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

                case BossState.Stationary:
                    // 제자리 모드는 거리와 상관없이 정해진 패턴만 쓴다. 이동하지 않으므로 사거리를 보지 않는다.
                    if (Time.time >= _nextAttackTime) _attackRoutine = StartCoroutine(AttackRoutine(_stationaryPattern));
                    break;
            }
        }

        // 패턴 목록을 통째로 바꾼다. 부르지 않으면 같은 오브젝트의 모든 패턴을 쓴다.
        public void SetPatterns(BossPattern[] patterns, BossPattern first = null)
        {
            _patterns = patterns;
            _forcedPattern = first;
            _nextPattern = null;
            _lastPatternIndex = -1;
            _sameInRow = 0;
        }

        public void SetPatternInterval(float interval)
        {
            _patternInterval = interval;
        }

        // minAttacks~maxAttacks번 공격할 때마다 쉰다. standTime초는 멈춰 서서 반격할 틈을 주고,
        // 이어서 roamTime초는 공격 없이 roamRadius 거리를 두고 대상을 쫓아다닌다.
        public void SetRestCycle(int minAttacks, int maxAttacks, float standTime, float roamTime, float roamRadius)
        {
            _burstMin = minAttacks;
            _burstMax = maxAttacks;
            _restStandTime = standTime;
            _restRoamTime = roamTime;
            _roamRadius = roamRadius;
            _attacksUntilRest = NextBurst();
        }

        // 진행 중인 공격은 끊지 않는다. 예고를 본 플레이어가 억울하지 않도록 끝까지 보여 준 뒤 멈춘다.
        public void Hold()
        {
            if (IsHaltedOrHolding()) return;

            _holdRequested = true;
            if (_state != BossState.Attack && _state != BossState.Recover) EnterHold();
        }

        // 이동 없이 pattern만 interval 간격으로 쓴다. 소환 중 웅크린 채 바위만 던지는 데 쓴다.
        public void RunStationary(BossPattern pattern, float interval)
        {
            if (_state == BossState.Dead || _state == BossState.Stopped) return;

            _holdRequested = false;
            _stationaryPattern = pattern;
            _stationaryInterval = interval;
            _nextAttackTime = Time.time + interval;
            StopAgent();
            if (_state != BossState.Attack && _state != BossState.Recover) _state = BossState.Stationary;
        }

        public void Resume()
        {
            if (_state == BossState.Dead || _state == BossState.Stopped) return;

            _holdRequested = false;
            _stationaryPattern = null;
            _nextPattern = null;
            if (_state == BossState.Hold || _state == BossState.Stationary)
            {
                _agent.isStopped = false;
                _state = BossState.Chase;
            }
        }

        private bool IsHaltedOrHolding()
        {
            return _state == BossState.Dead || _state == BossState.Stopped || _state == BossState.Hold;
        }

        private void EnterHold()
        {
            _holdRequested = false;
            _nextPattern = null;
            _state = BossState.Hold;
            StopAgent();
        }

        // 예고와 공격은 패턴 내부에서 이어지므로 컨트롤러는 패턴이 끝나길 기다렸다가 빈틈만 센다.
        private IEnumerator AttackRoutine(BossPattern pattern)
        {
            _state = BossState.Attack;
            _nextPattern = null;
            if (pattern == _forcedPattern) _forcedPattern = null;
            _currentPattern = pattern;
            // 거리 때문에 고른 패턴을 버리는 경우가 있어, 연속 횟수는 고를 때가 아니라 실제로 쓸 때 센다.
            int index = System.Array.IndexOf(_patterns, pattern);
            _sameInRow = index == _lastPatternIndex ? _sameInRow + 1 : 1;
            _lastPatternIndex = index;
            yield return pattern.Execute(_target);
            _currentPattern = null;
            OnAttackFinished?.Invoke();

            // 소환 직전에는 빈틈을 기다리지 않고 바로 멈춘다. 보스가 곧 무적이 되어 빈틈이 의미가 없다.
            if (_holdRequested)
            {
                EnterHold();
                yield break;
            }

            // 간격은 패턴이 끝난 시점부터 센다. 빈틈(Recover)도 이 시간에 포함된다.
            bool stationary = _stationaryPattern != null;
            _nextAttackTime = Time.time + (stationary ? _stationaryInterval : _patternInterval);
            _state = BossState.Recover;
            bool resting = !stationary && _burstMax > 0 && --_attacksUntilRest <= 0;
            if (resting)
            {
                _attacksUntilRest = NextBurst();
                StopAgent();
                yield return new WaitForSeconds(Mathf.Max(pattern.RecoverTime, _restStandTime));

                // 별도 코루틴으로 나누면 사망 때 함께 멈추지 않아 여기서 돈다.
                float roamEnd = Time.time + _restRoamTime;
                while (Time.time < roamEnd && !_holdRequested && _stationaryPattern == null)
                {
                    Roam();
                    yield return null;
                }
                StopAgent();
            }
            else
            {
                yield return new WaitForSeconds(pattern.RecoverTime);
            }

            // 빈틈 중에 Hold/RunStationary/Resume이 불렸을 수 있어 그 요청을 따른다.
            if (_holdRequested) EnterHold();
            else _state = _stationaryPattern != null ? BossState.Stationary : BossState.Chase;
        }

        private void Roam()
        {
            Vector3 offset = transform.position - _target.position;
            offset.y = 0f;
            if (offset.sqrMagnitude <= 0f) offset = Vector3.forward;

            Vector3 ahead = Quaternion.Euler(0f, _roamLeadAngle * _roamDirection, 0f) * offset.normalized;
            Vector3 point = _target.position + ahead * _roamRadius;
            point.y = 0f;
            // 벽에 막히면 반대 방향으로 돈다.
            if (!NavMesh.SamplePosition(point, out NavMeshHit hit, _roamNavSearchRadius, NavMesh.AllAreas))
            {
                _roamDirection = -_roamDirection;
                return;
            }

            _agent.isStopped = false;
            _agent.SetDestination(hit.position);
        }

        private int NextBurst()
        {
            // 정수 Random.Range는 최댓값을 포함하지 않는다.
            return UnityEngine.Random.Range(_burstMin, _burstMax + 1);
        }

        private BossPattern PickRandomPattern(float distance)
        {
            _candidates.Clear();
            for (int i = 0; i < _patterns.Length; i++)
            {
                if (_patterns[i].IsAvailable && distance >= _patterns[i].MinRange) _candidates.Add(i);
            }
            // 모든 패턴에 최소 거리가 걸려 고를 게 없으면 멈춰 서 버리므로, 그때는 거리를 무시한다.
            if (_candidates.Count == 0)
            {
                for (int i = 0; i < _patterns.Length; i++)
                {
                    if (_patterns[i].IsAvailable) _candidates.Add(i);
                }
            }
            if (_candidates.Count == 0) return null;

            // 직전 패턴만 남은 경우에는 연속 제한보다 거리 조건을 우선한다.
            if (_lastPatternIndex >= 0 && _sameInRow >= _maxSameInRow && _candidates.Count > 1)
            {
                _candidates.Remove(_lastPatternIndex);
            }

            return _patterns[_candidates[UnityEngine.Random.Range(0, _candidates.Count)]];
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
            StopAgent();
        }

        // isStopped만으로는 감속하며 미끄러지므로 속도도 즉시 0으로 만든다.
        private void StopAgent()
        {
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
