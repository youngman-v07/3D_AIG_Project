using System.Collections;
using System.Collections.Generic;
using BossRaid.Common;
using UnityEngine;

namespace BossRaid.Boss
{
    // 플레이어 주변 무작위 자리에 원형 예고를 띄우고, 예고가 차면 기둥이 떨어져 원 안을 친다.
    public class PillarDropZone : MonoBehaviour
    {
        [SerializeField] private SummonPool _pillarPool;
        [SerializeField] private GroundTelegraph _telegraphPrefab;
        [SerializeField] private float _dropInterval = 1.2f;
        // 플레이어 발밑에 계속 떨어지면 이동을 강요할 뿐이라 주변 반경 안에서 흩뿌린다.
        [SerializeField] private float _scatterRadius = 6f;
        [SerializeField] private float _telegraphTime = 1f;
        [SerializeField] private float _hitRadius = 2f;
        [SerializeField] private int _damage = 12;
        [SerializeField] private float _fallHeight = 12f;
        [SerializeField] private float _fallTime = 0.15f;
        [SerializeField] private float _pillarLifetime = 1.5f;
        [SerializeField] private LayerMask _targetMask;

        // 예고 표시 오브젝트는 계속 생겼다 사라지므로 한 번 만든 것을 돌려 쓴다. (풀링 대상)
        private readonly Stack<GroundTelegraph> _freeTelegraphs = new Stack<GroundTelegraph>();
        private readonly List<GroundTelegraph> _allTelegraphs = new List<GroundTelegraph>();
        private readonly HashSet<IDamageable> _hit = new HashSet<IDamageable>();
        private Coroutine _routine;

        private void OnDisable()
        {
            End();
        }

        public void Begin(Transform target)
        {
            End();
            if (target == null) return;

            _routine = StartCoroutine(DropLoop(target));
        }

        public void End()
        {
            // 진행 중이던 낙하 코루틴이 예고를 켠 채 끊기므로 모든 예고를 직접 끄고 되돌린다.
            StopAllCoroutines();
            _routine = null;
            _freeTelegraphs.Clear();
            for (int i = 0; i < _allTelegraphs.Count; i++)
            {
                if (_allTelegraphs[i] == null) continue;
                _allTelegraphs[i].Hide();
                _freeTelegraphs.Push(_allTelegraphs[i]);
            }
            // 씬 정리 중에는 풀이 먼저 파괴됐을 수 있다.
            if (_pillarPool != null) _pillarPool.ReturnAll();
        }

        private IEnumerator DropLoop(Transform target)
        {
            while (target != null)
            {
                yield return new WaitForSeconds(_dropInterval);
                if (target == null) yield break;

                Vector2 offset = Random.insideUnitCircle * _scatterRadius;
                Vector3 point = target.position + new Vector3(offset.x, 0f, offset.y);
                point.y = 0f;
                StartCoroutine(Drop(point));
            }
        }

        private IEnumerator Drop(Vector3 point)
        {
            GroundTelegraph telegraph = RentTelegraph();
            telegraph.ShowCircle(point, _hitRadius);
            yield return telegraph.Fill(_telegraphTime);
            telegraph.Hide();
            _freeTelegraphs.Push(telegraph);

            GameObject pillar = _pillarPool.Rent(point + Vector3.up * _fallHeight, Quaternion.identity);
            float elapsed = 0f;
            while (elapsed < _fallTime)
            {
                elapsed += Time.deltaTime;
                pillar.transform.position = Vector3.Lerp(point + Vector3.up * _fallHeight, point, Mathf.Clamp01(elapsed / _fallTime));
                yield return null;
            }

            _hit.Clear();
            HitArea.Circle(point, _hitRadius, _targetMask, _damage, _hit);

            yield return new WaitForSeconds(_pillarLifetime);
            _pillarPool.Return(pillar);
        }

        private GroundTelegraph RentTelegraph()
        {
            while (_freeTelegraphs.Count > 0)
            {
                GroundTelegraph pooled = _freeTelegraphs.Pop();
                if (pooled != null) return pooled;
            }

            GroundTelegraph created = Instantiate(_telegraphPrefab, transform);
            _allTelegraphs.Add(created);
            return created;
        }
    }
}
