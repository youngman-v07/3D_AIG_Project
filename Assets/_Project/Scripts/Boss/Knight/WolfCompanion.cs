using System;
using System.Collections;
using BossRaid.Common;
using UnityEngine;
using UnityEngine.AI;

namespace BossRaid.Boss
{
    // 1페이즈의 하얀 늑대. HP는 없고, 맞은 데미지가 쌓이면 잠시 기절한다. 그래서 Health 대신 IDamageable을 직접 구현한다.
    [RequireComponent(typeof(NavMeshAgent))]
    public class WolfCompanion : MonoBehaviour, IDamageable
    {
        private const float MinSqrDistance = 0.0001f;

        [SerializeField] private Transform _target;
        [SerializeField] private GameManager _gameManager;
        [SerializeField] private Health _bossHealth;
        [SerializeField] private TelegraphGate _gate;
        // 기절을 자세로 보여 주기 위해 기울이는 몸. 루트는 에이전트가 쓰므로 자식을 돌린다.
        [SerializeField] private Transform _body;
        [SerializeField] private float _detectionRange = 25f;
        [SerializeField] private float _orbitMinRadius = 8f;
        [SerializeField] private float _orbitMaxRadius = 12f;
        // 현재 위치에서 이 각도만큼 앞선 지점을 향해 가서 플레이어 주위를 돈다.
        [SerializeField] private float _orbitLeadAngle = 35f;
        [SerializeField] private float _orbitRadiusInterval = 2f;
        [SerializeField] private float _navSearchRadius = 2f;
        [SerializeField] private float _arriveDistance = 0.6f;
        [SerializeField] private float _attackInterval = 6f;
        [SerializeField, Min(1)] private int _staggerThreshold = 160;
        [SerializeField] private float _staggerTime = 6f;
        [SerializeField] private Vector3 _staggeredAngles = new Vector3(0f, 0f, 80f);

        private NavMeshAgent _agent;
        private WolfAttack[] _attacks;
        private WolfAttack _currentAttack;
        private Coroutine _attackRoutine;
        private Coroutine _staggerRoutine;
        private Action _onReservedStaggered;
        private Quaternion _bodyRestRotation;
        private bool _engaged;
        private bool _reserved;
        private bool _standingDown;
        private bool _stopped;
        private int _accumulated;
        private float _nextAttackTime;
        private float _orbitRadius;
        private float _nextRadiusTime;
        private float _orbitDirection = 1f;

        // 0~1. 머리 위 게이지가 구독한다.
        public event Action<float> OnStaggerGaugeChanged;
        public event Action<bool> OnStaggerChanged;

        public bool IsStaggered { get; private set; }
        public bool IsIdle => _attackRoutine == null && !_reserved;
        public bool CanAct => isActiveAndEnabled && !_stopped && !_standingDown && !IsStaggered && IsIdle;

        private void Awake()
        {
            _agent = GetComponent<NavMeshAgent>();
            _attacks = GetComponents<WolfAttack>();
            _bodyRestRotation = _body.localRotation;
            _orbitRadius = _orbitMaxRadius;
        }

        private void OnEnable()
        {
            _gameManager.OnGameEnded += HandleGameEnded;
            _bossHealth.OnDeath += Halt;
        }

        private void OnDisable()
        {
            _gameManager.OnGameEnded -= HandleGameEnded;
            _bossHealth.OnDeath -= Halt;
        }

        private void Update()
        {
            if (!CanAct) return;

            if (!_engaged)
            {
                if (FlatDistanceToTarget() <= _detectionRange) Engage();
                return;
            }

            Orbit();
            if (Time.time >= _nextAttackTime && _gate.IsFree && _attacks.Length > 0)
            {
                _attackRoutine = StartCoroutine(Attack(_attacks[UnityEngine.Random.Range(0, _attacks.Length)]));
            }
        }

        public void TakeDamage(int amount, Vector3 hitPoint)
        {
            // 기절 중에 쌓이면 일어나자마자 다시 쓰러지므로 받지 않는다.
            if (_stopped || _standingDown || IsStaggered || amount <= 0) return;

            if (!_engaged) Engage();
            _accumulated = Mathf.Min(_staggerThreshold, _accumulated + amount);
            OnStaggerGaugeChanged?.Invoke((float)_accumulated / _staggerThreshold);
            if (_accumulated >= _staggerThreshold) Stagger();
        }

        // 협공처럼 다른 쪽이 늑대를 지휘할 때 먼저 잡아 둔다. 기절하면 onStaggered로 알린다.
        public bool TryReserve(Action onStaggered)
        {
            if (!CanAct) return false;

            _engaged = true;
            _reserved = true;
            _onReservedStaggered = onStaggered;
            StopMoving();
            return true;
        }

        public void EndReserve()
        {
            if (!_reserved) return;

            _reserved = false;
            _onReservedStaggered = null;
            _nextAttackTime = Time.time + _attackInterval;
            StopMoving();
        }

        // 페이즈 전환 직전: 진행 중인 공격은 끝까지 보여 주고 새 공격은 하지 않는다.
        public void StandDown()
        {
            _standingDown = true;
            if (IsStaggered) Recover();
            if (IsIdle) StopMoving();
        }

        public void Vanish()
        {
            Halt();
            gameObject.SetActive(false);
        }

        // point 근처까지 달린다. 길이 막혀도 timeout이 지나면 끝난다.
        public IEnumerator RunTo(Vector3 point, float timeout)
        {
            if (!NavMesh.SamplePosition(point, out NavMeshHit hit, _navSearchRadius, NavMesh.AllAreas)) yield break;

            _agent.isStopped = false;
            _agent.SetDestination(hit.position);
            float elapsed = 0f;
            while (elapsed < timeout && (_agent.pathPending || _agent.remainingDistance > _arriveDistance))
            {
                elapsed += Time.deltaTime;
                yield return null;
            }
            StopMoving();
        }

        // isStopped만으로는 감속하며 미끄러지므로 속도도 즉시 0으로 만든다.
        public void StopMoving()
        {
            // 컷신은 에이전트를 끄고 늑대를 옮기므로 그때는 건드리지 않는다.
            if (!_agent.isActiveAndEnabled || !_agent.isOnNavMesh) return;

            _agent.isStopped = true;
            _agent.velocity = Vector3.zero;
        }

        private void Engage()
        {
            _engaged = true;
            _nextAttackTime = Time.time + _attackInterval;
        }

        private IEnumerator Attack(WolfAttack attack)
        {
            _currentAttack = attack;
            yield return attack.Prepare(_target);
            // 기사의 예고가 끝날 때까지 기다려야 무엇을 피할지 읽을 수 있다.
            StopMoving();
            yield return _gate.Acquire(this);
            yield return attack.Execute(_target);
            _gate.Release(this);

            _currentAttack = null;
            _attackRoutine = null;
            _nextAttackTime = Time.time + _attackInterval;
            StopMoving();
        }

        private void Interrupt()
        {
            if (_attackRoutine != null) StopCoroutine(_attackRoutine);
            _attackRoutine = null;
            if (_currentAttack != null) _currentAttack.Cancel();
            _currentAttack = null;
            _gate.Release(this);
            StopMoving();
        }

        private void Stagger()
        {
            Interrupt();
            IsStaggered = true;

            Action reservedBy = _onReservedStaggered;
            _reserved = false;
            _onReservedStaggered = null;
            reservedBy?.Invoke();

            _body.localRotation = _bodyRestRotation * Quaternion.Euler(_staggeredAngles);
            OnStaggerChanged?.Invoke(true);
            _staggerRoutine = StartCoroutine(RecoverAfter(_staggerTime));
        }

        private IEnumerator RecoverAfter(float delay)
        {
            yield return new WaitForSeconds(delay);
            _staggerRoutine = null;
            Recover();
        }

        private void Recover()
        {
            if (_staggerRoutine != null) StopCoroutine(_staggerRoutine);
            _staggerRoutine = null;

            IsStaggered = false;
            _accumulated = 0;
            _body.localRotation = _bodyRestRotation;
            _nextAttackTime = Time.time + _attackInterval;
            OnStaggerGaugeChanged?.Invoke(0f);
            OnStaggerChanged?.Invoke(false);
        }

        private void HandleGameEnded(bool won)
        {
            Halt();
        }

        private void Halt()
        {
            if (_stopped) return;

            _stopped = true;
            Interrupt();
            if (_staggerRoutine != null) StopCoroutine(_staggerRoutine);
            _staggerRoutine = null;
        }

        private void Orbit()
        {
            if (Time.time >= _nextRadiusTime)
            {
                _nextRadiusTime = Time.time + _orbitRadiusInterval;
                _orbitRadius = UnityEngine.Random.Range(_orbitMinRadius, _orbitMaxRadius);
            }

            Vector3 offset = transform.position - _target.position;
            offset.y = 0f;
            if (offset.sqrMagnitude < MinSqrDistance) offset = Vector3.forward;

            Vector3 ahead = Quaternion.Euler(0f, _orbitLeadAngle * _orbitDirection, 0f) * offset.normalized;
            Vector3 point = _target.position + ahead * _orbitRadius;
            point.y = 0f;

            // 벽에 막히면 반대 방향으로 돈다.
            if (!NavMesh.SamplePosition(point, out NavMeshHit hit, _navSearchRadius, NavMesh.AllAreas))
            {
                _orbitDirection = -_orbitDirection;
                return;
            }

            _agent.isStopped = false;
            _agent.SetDestination(hit.position);
        }

        private float FlatDistanceToTarget()
        {
            Vector3 offset = _target.position - transform.position;
            offset.y = 0f;
            return offset.magnitude;
        }
    }
}
