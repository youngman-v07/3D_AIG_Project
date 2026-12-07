using System.Collections;
using System.Collections.Generic;
using BossRaid.Common;
using UnityEngine;

namespace BossRaid.Boss
{
    // 바닥을 부채꼴 구역으로 나눠 안전 구역만 비우고, 예고 후 나머지에 낙뢰·창 판정을 한다. 발코니 심판과 3페이즈 심판이 함께 쓴다.
    public class SectorJudgment : MonoBehaviour
    {
        private const float FullAngle = 360f;

        // 구역 하나당 예고 하나가 필요해서 구역 수의 최댓값은 이 배열 길이다.
        [SerializeField] private GroundTelegraph[] _telegraphs;
        [SerializeField] private SummonPool _lightningPool;
        [SerializeField] private SummonPool _spearPool;
        [SerializeField] private LayerMask _targetMask;
        [SerializeField] private Transform _player;
        // 아레나 바닥은 타원이라 안전 구역이 벽 밖을 가리키지 않게 구역 중심이 이 안에 있는지 본다.
        [SerializeField] private Vector2 _arenaCenter = Vector2.zero;
        [SerializeField] private float _arenaRadiusX = 45f;
        [SerializeField] private float _arenaRadiusZ = 43.5f;
        // 구역 중심점을 부채꼴 중간 깊이로 잡아, 바깥 가장자리만 벽에 걸친 구역도 안전 후보로 남긴다.
        [SerializeField, Range(0.1f, 1f)] private float _centroidRatio = 0.5f;
        [SerializeField, Min(0)] private int _lightningPerSector = 3;
        [SerializeField, Range(0.1f, 1f)] private float _lightningMinRadiusRatio = 0.2f;
        [SerializeField, Range(0.1f, 1f)] private float _lightningMaxRadiusRatio = 0.95f;
        [SerializeField, Range(0.1f, 1f)] private float _spearRadiusRatio = 0.6f;
        [SerializeField] private float _spearHeight = 0f;
        // 판정이 나간 뒤 연출이 보일 시간.
        [SerializeField, Min(0f)] private float _strikeDuration = 0.6f;
        [SerializeField, Range(0f, 1f)] private float _lightningSpreadRatio = 0.5f;
        [SerializeField] private float _lightningHeight = 0f;

        private readonly List<int> _lastSafeSectors = new List<int>();
        private int _runId;

        public IReadOnlyList<int> LastSafeSectors => _lastSafeSectors;

        private void OnDisable()
        {
            Cancel();
        }

        public IEnumerator Run(int sectorCount, int safeCount, float telegraphTime, int damage, Transform center, float radius,
            bool spears, bool lightning, Transform[] avoidPoints = null, int[] avoidSafeSectors = null)
        {
            Cancel();
            int runId = _runId;
            _lastSafeSectors.Clear();

            // 연결이 빠진 채 실행돼도 보스 패턴 전체가 멈추지 않게 판정 없이 끝낸다.
            if (center == null || !HasValidTelegraphs()) yield break;

            // 구역마다 예고가 하나씩 필요해서, 준비된 예고보다 많은 구역은 만들 수 없다.
            sectorCount = Mathf.Clamp(sectorCount, 1, _telegraphs.Length);
            safeCount = Mathf.Clamp(safeCount, 0, sectorCount);
            float step = FullAngle / sectorCount;
            // 보스가 움직여도 예고 위치가 따라가지 않도록 시작 시점의 위치로 고정한다.
            Vector3 origin = center.position;

            bool[] safe = PickSafeSectors(sectorCount, safeCount, origin, radius, step, avoidPoints, avoidSafeSectors);
            for (int i = 0; i < sectorCount; i++)
            {
                if (safe[i]) _lastSafeSectors.Add(i);
            }

            for (int i = 0; i < sectorCount; i++)
            {
                if (!safe[i]) _telegraphs[i].ShowSector(origin, i * step, radius, step);
            }

            float elapsed = 0f;
            while (elapsed < telegraphTime)
            {
                elapsed += Time.deltaTime;
                float t = telegraphTime > 0f ? elapsed / telegraphTime : 1f;
                for (int i = 0; i < sectorCount; i++)
                {
                    if (!safe[i]) _telegraphs[i].SetFill(t);
                }
                yield return null;
                if (runId != _runId) yield break;
            }

            HashSet<IDamageable> alreadyHit = new HashSet<IDamageable>();
            for (int i = 0; i < sectorCount; i++)
            {
                if (safe[i]) continue;

                _telegraphs[i].Hide();
                Vector3 direction = SectorDirection(i * step);
                HitArea.Sector(origin, direction, radius, step, _targetMask, damage, alreadyHit);
                if (spears) RentSpear(origin, direction, radius);
                if (lightning) RentLightning(origin, i * step, radius, step);
            }

            yield return new WaitForSeconds(_strikeDuration);
            if (runId != _runId) yield break;

            ReleaseAll();
        }

        public void Cancel()
        {
            // 진행 중인 Run이 다음 프레임에 스스로 빠져나가도록 번호를 바꾼다.
            _runId++;
            ReleaseAll();
        }

        private void ReleaseAll()
        {
            if (_telegraphs != null)
            {
                for (int i = 0; i < _telegraphs.Length; i++)
                {
                    if (_telegraphs[i] != null) _telegraphs[i].Hide();
                }
            }
            if (_lightningPool != null) _lightningPool.ReturnAll();
            if (_spearPool != null) _spearPool.ReturnAll();
        }

        private bool HasValidTelegraphs()
        {
            if (_telegraphs == null || _telegraphs.Length == 0) return false;

            for (int i = 0; i < _telegraphs.Length; i++)
            {
                if (_telegraphs[i] == null) return false;
            }
            return true;
        }

        private bool[] PickSafeSectors(int sectorCount, int safeCount, Vector3 origin, float radius, float step, Transform[] avoidPoints,
            int[] avoidSafeSectors)
        {
            bool[] safe = new bool[sectorCount];
            if (safeCount <= 0) return safe;

            int playerSector = _player != null ? SectorIndexOf(_player.position, origin, sectorCount, step) : 0;

            bool[] blocked = new bool[sectorCount];
            if (avoidPoints != null)
            {
                for (int i = 0; i < avoidPoints.Length; i++)
                {
                    if (avoidPoints[i] != null) blocked[SectorIndexOf(avoidPoints[i].position, origin, sectorCount, step)] = true;
                }
            }

            List<int> candidates = new List<int>();
            for (int i = 0; i < sectorCount; i++)
            {
                if (!blocked[i] && IsInsideArena(SectorCentroid(origin, i * step, radius))) candidates.Add(i);
            }

            // 직전 심판의 안전 구역은 가능하면 피해 연속 심판마다 위치가 바뀌게 한다. 후보가 모자라면 무시한다.
            if (avoidSafeSectors != null)
            {
                List<int> fresh = candidates.FindAll(i => System.Array.IndexOf(avoidSafeSectors, i) < 0);
                if (fresh.Count >= safeCount) candidates = fresh;
            }

            // 후보가 하나도 없는 극단적인 경우에도 플레이어 구역은 안전하게 남겨 부당한 즉사를 피한다.
            if (candidates.Count == 0) candidates.Add(playerSector);

            List<int> nearPlayer = candidates.FindAll(i => CircularDistance(i, playerSector, sectorCount) <= 1);
            int first = nearPlayer.Count > 0
                ? nearPlayer[Random.Range(0, nearPlayer.Count)]
                : NearestTo(candidates, playerSector, sectorCount);
            safe[first] = true;
            candidates.Remove(first);

            // 안전 구역이 여러 개면 서로 붙어 있어야 한 번에 피신할 수 있다.
            for (int picked = 1; picked < safeCount; picked++)
            {
                if (candidates.Count == 0) candidates = AllUnsafe(safe);
                if (candidates.Count == 0) break;

                int next = NearestTo(candidates, first, sectorCount);
                safe[next] = true;
                candidates.Remove(next);
            }
            return safe;
        }

        private static List<int> AllUnsafe(bool[] safe)
        {
            List<int> result = new List<int>();
            for (int i = 0; i < safe.Length; i++)
            {
                if (!safe[i]) result.Add(i);
            }
            return result;
        }

        // 거리가 같은 후보 중에서는 무작위로 골라 매번 같은 쪽이 안전해지지 않게 한다.
        private static int NearestTo(List<int> candidates, int target, int sectorCount)
        {
            int best = int.MaxValue;
            List<int> ties = new List<int>();
            for (int i = 0; i < candidates.Count; i++)
            {
                int distance = CircularDistance(candidates[i], target, sectorCount);
                if (distance < best)
                {
                    best = distance;
                    ties.Clear();
                }
                if (distance == best) ties.Add(candidates[i]);
            }
            return ties[Random.Range(0, ties.Count)];
        }

        private static int CircularDistance(int a, int b, int sectorCount)
        {
            int distance = Mathf.Abs(a - b);
            return Mathf.Min(distance, sectorCount - distance);
        }

        // 구역 i는 yaw = i * step 방향이 중심이라, 가장 가까운 중심으로 반올림하면 소속 구역이 된다.
        private static int SectorIndexOf(Vector3 point, Vector3 origin, int sectorCount, float step)
        {
            Vector3 flat = point - origin;
            float yaw = Mathf.Atan2(flat.x, flat.z) * Mathf.Rad2Deg;
            yaw = (yaw % FullAngle + FullAngle) % FullAngle;
            return Mathf.RoundToInt(yaw / step) % sectorCount;
        }

        private static Vector3 SectorDirection(float yaw)
        {
            return Quaternion.Euler(0f, yaw, 0f) * Vector3.forward;
        }

        private Vector3 SectorCentroid(Vector3 origin, float yaw, float radius)
        {
            return origin + SectorDirection(yaw) * (radius * _centroidRatio);
        }

        private bool IsInsideArena(Vector3 point)
        {
            float x = (point.x - _arenaCenter.x) / _arenaRadiusX;
            float z = (point.z - _arenaCenter.y) / _arenaRadiusZ;
            return x * x + z * z <= 1f;
        }

        private void RentSpear(Vector3 origin, Vector3 direction, float radius)
        {
            if (_spearPool == null) return;

            Vector3 position = origin + direction * (radius * _spearRadiusRatio);
            position.y = _spearHeight;
            _spearPool.Rent(position, Quaternion.LookRotation(direction));
        }

        private void RentLightning(Vector3 origin, float centerYaw, float radius, float step)
        {
            if (_lightningPool == null) return;

            for (int i = 0; i < _lightningPerSector; i++)
            {
                float yaw = centerYaw + Random.Range(-step * _lightningSpreadRatio, step * _lightningSpreadRatio);
                float distance = radius * Random.Range(_lightningMinRadiusRatio, _lightningMaxRadiusRatio);
                Vector3 position = origin + SectorDirection(yaw) * distance;
                position.y = _lightningHeight;
                _lightningPool.Rent(position, Quaternion.identity);
            }
        }
    }
}
