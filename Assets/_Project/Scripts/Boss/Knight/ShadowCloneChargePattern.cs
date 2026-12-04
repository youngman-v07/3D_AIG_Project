using System.Collections;
using System.Collections.Generic;
using BossRaid.Common;
using UnityEngine;
using UnityEngine.AI;

namespace BossRaid.Boss
{
    // 검은 늑대: 본체와 분신 둘이 서로 다른 방향에서 차례로 돌진한다. 분신은 콜라이더가 없어 맞지 않는다.
    [RequireComponent(typeof(NavMeshAgent))]
    public class ShadowCloneChargePattern : GatedPattern
    {
        private const float FullAngle = 360f;
        private const float HitHeight = 1f;

        [SerializeField] private float _interval = 0.7f;
        [SerializeField] private float _telegraphTime = 1.2f;
        [SerializeField] private float _startDistance = 14f;
        [SerializeField] private float _chargeDistance = 30f;
        [SerializeField] private float _speed = 28f;
        [SerializeField] private float _width = 4f;
        [SerializeField] private int _damage = 20;
        [SerializeField] private float _navSearchRadius = 4f;
        // 돌진 하나에 예고 하나. 길이가 돌진 횟수이고, 분신은 그보다 하나 적다.
        [SerializeField] private GroundTelegraph[] _telegraphs;
        // 씬에 미리 두고 켜고 끄며 다시 쓴다(풀링 대상).
        [SerializeField] private Transform[] _clones;

        private NavMeshAgent _agent;
        private WolfMotion _motion;
        private HashSet<IDamageable>[] _alreadyHit;
        private Coroutine[] _charges;
        private int _running;

        private void Awake()
        {
            _agent = GetComponent<NavMeshAgent>();
            _motion = GetComponent<WolfMotion>();
            _charges = new Coroutine[_telegraphs.Length];
            _alreadyHit = new HashSet<IDamageable>[_telegraphs.Length];
            for (int i = 0; i < _alreadyHit.Length; i++) _alreadyHit[i] = new HashSet<IDamageable>();
            HideClones();
        }

        public override IEnumerator Execute(Transform target)
        {
            yield return Gate.Acquire(this);

            float baseYaw = Random.Range(0f, FullAngle);
            // 어느 것이 진짜인지 순서로 외울 수 없게 본체의 차례를 섞는다.
            int real = Random.Range(0, _telegraphs.Length);
            int nextClone = 0;
            _running = 0;

            for (int i = 0; i < _telegraphs.Length; i++)
            {
                Transform clone = i == real ? null : _clones[nextClone++];
                Vector3 outward = Quaternion.Euler(0f, baseYaw + FullAngle / _telegraphs.Length * i, 0f) * Vector3.forward;
                _running++;
                _charges[i] = StartCoroutine(Charge(i, clone, target.position, outward));
                if (i < _telegraphs.Length - 1) yield return new WaitForSeconds(_interval);
            }

            while (_running > 0) yield return null;
            Gate.Release(this);
        }

        protected override void Cleanup()
        {
            // 직접 시작한 코루틴은 컨트롤러가 Execute를 멈춰도 계속 돈다.
            for (int i = 0; i < _charges.Length; i++)
            {
                if (_charges[i] != null) StopCoroutine(_charges[i]);
                _charges[i] = null;
                _telegraphs[i].Hide();
            }
            _running = 0;
            HideClones();
            _motion.Rest();
        }

        private IEnumerator Charge(int index, Transform clone, Vector3 aim, Vector3 outward)
        {
            // NavMesh 밖에서 재면 결과가 틀어지므로, 대상 위치부터 NavMesh 위로 보정한다.
            Vector3 center = Flatten(AgentMotion.OnNavMesh(aim, _navSearchRadius, GroundPosition));
            // 시작점은 벽 너머로 나가지 않게 대상에서 바깥으로 잰 NavMesh 가장자리까지만 둔다.
            Vector3 start = NavMesh.Raycast(center, center + outward * _startDistance, out NavMeshHit edge, NavMesh.AllAreas)
                ? Flatten(edge.position)
                : center + outward * _startDistance;
            Vector3 direction = -outward;
            float distance = NavMesh.Raycast(start, start + direction * _chargeDistance, out NavMeshHit end, NavMesh.AllAreas)
                ? Vector3.Distance(start, Flatten(end.position))
                : _chargeDistance;

            Transform body = clone != null ? clone : transform;
            if (clone == null)
            {
                _agent.Warp(start);
                transform.rotation = Quaternion.LookRotation(direction);
            }
            else
            {
                clone.SetPositionAndRotation(start, Quaternion.LookRotation(direction));
                clone.gameObject.SetActive(true);
            }

            // 분신도 본체와 같은 자세를 보여야 동작으로 진짜를 가려낼 수 없다.
            WolfMotion motion = clone != null ? clone.GetComponent<WolfMotion>() : _motion;
            motion.Windup(WolfAction.ChargeWindup, 0, _telegraphTime);

            GroundTelegraph telegraph = _telegraphs[index];
            telegraph.ShowStrip(start, direction, _width, distance);
            yield return telegraph.Fill(_telegraphTime);

            HashSet<IDamageable> alreadyHit = _alreadyHit[index];
            alreadyHit.Clear();
            motion.Loop(WolfAction.Gallop);
            float travelled = 0f;
            while (travelled < distance)
            {
                float step = Mathf.Min(_speed * Time.deltaTime, distance - travelled);
                if (clone == null) _agent.Move(direction * step);
                else clone.position += direction * step;
                travelled += step;
                HitArea.Circle(Flatten(body.position) + Vector3.up * HitHeight, _width * 0.5f, TargetMask, _damage, alreadyHit);
                yield return null;
            }

            telegraph.Hide();
            if (clone != null) clone.gameObject.SetActive(false);
            else motion.Follow(WolfAction.Skid);
            _charges[index] = null;
            _running--;
        }

        private void HideClones()
        {
            foreach (Transform clone in _clones) clone.gameObject.SetActive(false);
        }

        private static Vector3 Flatten(Vector3 point)
        {
            point.y = 0f;
            return point;
        }
    }
}
