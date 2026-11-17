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
        private enum BossState { Idle, Chase, Telegraph, Attack, Recover, Dead }

        [SerializeField] private Transform _target;
        [SerializeField] private float _detectionRange = 20f;
        [SerializeField] private float _attackRange = 6f;
        [SerializeField] private float _telegraphTime = 1f;
        [SerializeField] private float _attackTime = 0.5f;
        [SerializeField] private float _recoverTime = 1.5f;

        // 인스펙터에서 현재 상태를 확인하기 위해 직렬화한다.
        [SerializeField] private BossState _state = BossState.Idle;

        private NavMeshAgent _agent;
        private Health _health;
        private Coroutine _attackRoutine;

        private void Awake()
        {
            _agent = GetComponent<NavMeshAgent>();
            _health = GetComponent<Health>();
        }

        private void OnEnable()
        {
            _health.OnDeath += HandleDeath;
        }

        private void OnDisable()
        {
            _health.OnDeath -= HandleDeath;
        }

        private void Update()
        {
            switch (_state)
            {
                case BossState.Idle:
                    if (FlatDistanceToTarget() <= _detectionRange) _state = BossState.Chase;
                    break;

                case BossState.Chase:
                    _agent.SetDestination(_target.position);
                    if (FlatDistanceToTarget() <= _attackRange)
                    {
                        _agent.isStopped = true;
                        _attackRoutine = StartCoroutine(AttackRoutine());
                    }
                    break;
            }
        }

        // 예고 → 공격 → 빈틈은 시간 순서대로 읽히도록 코루틴 하나로 묶는다.
        private IEnumerator AttackRoutine()
        {
            _state = BossState.Telegraph;
            yield return new WaitForSeconds(_telegraphTime);

            _state = BossState.Attack;
            yield return new WaitForSeconds(_attackTime);

            _state = BossState.Recover;
            yield return new WaitForSeconds(_recoverTime);

            _agent.isStopped = false;
            _state = BossState.Chase;
        }

        private void HandleDeath()
        {
            if (_attackRoutine != null) StopCoroutine(_attackRoutine);
            _state = BossState.Dead;
            _agent.isStopped = true;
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
