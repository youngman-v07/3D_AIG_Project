using System;
using System.Collections;
using BossRaid.Common;
using UnityEngine;
using UnityEngine.AI;

namespace BossRaid.Boss
{
    // 플레이어를 쫓아가 사거리 안에서 멈추고 공격한다. 공격 내용은 같은 오브젝트의 MinionAttack이 맡는다.
    [RequireComponent(typeof(NavMeshAgent))]
    [RequireComponent(typeof(Health))]
    public class MinionController : MonoBehaviour
    {
        private const float MinFacingSqrDistance = 0.0001f;

        // 소환될 때는 Init으로 받는다. 테스트로 씬에 직접 놓을 때만 인스펙터에서 채운다.
        [SerializeField] private Transform _target;
        [SerializeField] private GameManager _gameManager;
        [SerializeField] private float _sinkTime = 0.5f;
        [SerializeField] private float _sinkDepth = 1.5f;
        // 0이면 즉시 돌아선다. 방패병은 즉시 돌아서면 뒤를 잡을 수 없어 사실상 무적이 되므로 제한한다.
        [SerializeField, Min(0f)] private float _turnSpeed;

        private NavMeshAgent _agent;
        private Health _health;
        private MinionAttack _attack;
        private Coroutine _attackRoutine;
        private float _nextAttackTime;
        private bool _attacking;
        private bool _halted;

        public event Action<MinionController> OnDied;

        public Transform Target => _target;

        private void Awake()
        {
            _agent = GetComponent<NavMeshAgent>();
            _health = GetComponent<Health>();
            _attack = GetComponent<MinionAttack>();
        }

        private void OnEnable()
        {
            _health.OnDeath += HandleDeath;
            if (_gameManager != null) _gameManager.OnGameEnded += HandleGameEnded;
        }

        private void OnDisable()
        {
            _health.OnDeath -= HandleDeath;
            if (_gameManager != null) _gameManager.OnGameEnded -= HandleGameEnded;
        }

        public void Init(Transform target, GameManager gameManager)
        {
            if (_gameManager != null) _gameManager.OnGameEnded -= HandleGameEnded;
            _target = target;
            _gameManager = gameManager;
            if (isActiveAndEnabled) _gameManager.OnGameEnded += HandleGameEnded;
        }

        private void Update()
        {
            if (_halted || _attacking || _target == null) return;

            float distance = FlatDistanceToTarget();
            bool inRange = distance <= _attack.AttackRange;
            _agent.isStopped = inRange;
            if (!inRange)
            {
                _agent.SetDestination(_target.position);
                return;
            }

            // isStopped만으로는 감속하며 미끄러지므로 속도를 즉시 0으로 만든다.
            _agent.velocity = Vector3.zero;
            Face(_target.position);
            if (Time.time >= _nextAttackTime) _attackRoutine = StartCoroutine(AttackRoutine());
        }

        private IEnumerator AttackRoutine()
        {
            _attacking = true;
            yield return _attack.Execute(_target);
            _nextAttackTime = Time.time + _attack.Cooldown;
            _attacking = false;
        }

        private void HandleDeath()
        {
            Halt();
            StartCoroutine(SinkAndVanish());
        }

        private void HandleGameEnded(bool won)
        {
            Halt();
        }

        private void Halt()
        {
            if (_halted) return;
            _halted = true;
            if (_attackRoutine != null) StopCoroutine(_attackRoutine);
            _attack.Cancel();
            _attacking = false;
            _agent.isStopped = true;
            _agent.velocity = Vector3.zero;
        }

        // 바닥으로 가라앉으며 사라져야 쓰러진 게 읽힌다. NavMeshAgent가 높이를 되돌리지 않도록 먼저 끈다.
        private IEnumerator SinkAndVanish()
        {
            _agent.enabled = false;
            Vector3 start = transform.position;
            float elapsed = 0f;
            while (elapsed < _sinkTime)
            {
                elapsed += Time.deltaTime;
                transform.position = start + Vector3.down * (_sinkDepth * Mathf.Clamp01(elapsed / _sinkTime));
                yield return null;
            }
            gameObject.SetActive(false);
            OnDied?.Invoke(this);
        }

        private void Face(Vector3 point)
        {
            Vector3 toPoint = point - transform.position;
            toPoint.y = 0f;
            if (toPoint.sqrMagnitude < MinFacingSqrDistance) return;

            Quaternion look = Quaternion.LookRotation(toPoint);
            transform.rotation = _turnSpeed > 0f
                ? Quaternion.RotateTowards(transform.rotation, look, _turnSpeed * Time.deltaTime)
                : look;
        }

        // 미니언과 플레이어의 피벗 높이가 달라 y를 빼고 잰다.
        private float FlatDistanceToTarget()
        {
            Vector3 offset = _target.position - transform.position;
            offset.y = 0f;
            return offset.magnitude;
        }
    }
}
