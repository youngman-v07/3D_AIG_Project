using System.Collections;
using System.Collections.Generic;
using BossRaid.Common;
using UnityEngine;

namespace BossRaid.Boss
{
    // 지정한 화로 자리에 낙뢰를 떨어뜨리고, 맞은 자리를 지속 피해 지대로 만든다.
    // RoundDirector의 라운드 시작/종료 이벤트에서 켜고 끈다.
    // 검투사도 같은 피해를 받으므로, 플레이어가 검투사를 불길로 끌어들이는 기믹으로 쓸 수 있다.
    public class BrazierFloor : MonoBehaviour
    {
        // 틱이 너무 촘촘하면 서 있는 것만으로 체력이 녹아 회피 판단이 의미 없어진다.
        private const float MinTickInterval = 0.65f;
        // HitArea의 버퍼(8)로는 플레이어와 검투사 무리가 한 화로에 겹칠 때 일부가 빠진다.
        private const int MaxHits = 16;

        [SerializeField] private Transform[] _braziers;
        [SerializeField] private GameObject[] _fireEffects;
        [SerializeField] private float _radius = 2.5f;
        [SerializeField] private int _damage = 5;
        [SerializeField, Min(MinTickInterval)] private float _tickInterval = 0.8f;
        // 플레이어와 검투사 레이어를 모두 넣어야 기믹이 성립한다.
        [SerializeField] private LayerMask _targetMask;

        // 불길이 왜 생겼는지 보이도록, 켜지기 전에 예고 원과 낙뢰를 먼저 보여 준다.
        [SerializeField] private GroundTelegraph _telegraphPrefab;
        [SerializeField] private SummonPool _boltPool;
        [SerializeField, Min(0f)] private float _strikeTelegraphTime = 1.2f;
        [SerializeField] private int _strikeDamage = 15;
        [SerializeField, Min(0f)] private float _boltVisualTime = 0.3f;

        private readonly HashSet<IDamageable> _hit = new HashSet<IDamageable>();
        private readonly Collider[] _buffer = new Collider[MaxHits];
        private readonly List<GameObject> _bolts = new List<GameObject>();
        private GroundTelegraph[] _telegraphs;
        private Coroutine _routine;

        private void Awake()
        {
            // 예고 원은 라운드마다 다시 쓰므로 화로 수만큼 한 번만 만든다.
            if (_telegraphPrefab == null) return;
            _telegraphs = new GroundTelegraph[_braziers.Length];
            for (int i = 0; i < _braziers.Length; i++)
            {
                _telegraphs[i] = Instantiate(_telegraphPrefab, transform);
                _telegraphs[i].Hide();
            }
        }

        private void OnDisable()
        {
            Deactivate();
        }

        public void Activate()
        {
            if (_routine != null) return;

            _routine = StartCoroutine(StrikeThenBurn());
        }

        public void Deactivate()
        {
            if (_routine != null)
            {
                StopCoroutine(_routine);
                _routine = null;
            }
            // 낙뢰 도중에 끊기면 예고 원과 빌린 번개가 남는다.
            HideTelegraphs();
            ReturnBolts();
            SetEffects(false);
        }

        private IEnumerator StrikeThenBurn()
        {
            yield return Strike();
            SetEffects(true);

            float interval = Mathf.Max(MinTickInterval, _tickInterval);
            while (true)
            {
                yield return new WaitForSeconds(interval);

                // 화로 범위가 겹쳐도 한 틱에 대상당 1회만 맞게 틱마다 비운다.
                _hit.Clear();
                for (int i = 0; i < _braziers.Length; i++)
                {
                    if (_braziers[i] != null) Burn(_braziers[i].position, _damage);
                }
            }
        }

        private IEnumerator Strike()
        {
            if (_telegraphs != null)
            {
                for (int i = 0; i < _telegraphs.Length; i++)
                {
                    if (_braziers[i] != null) _telegraphs[i].ShowCircle(Ground(_braziers[i].position), _radius);
                }
                float elapsed = 0f;
                while (elapsed < _strikeTelegraphTime)
                {
                    elapsed += Time.deltaTime;
                    float t = _strikeTelegraphTime > 0f ? elapsed / _strikeTelegraphTime : 1f;
                    for (int i = 0; i < _telegraphs.Length; i++) _telegraphs[i].SetFill(t);
                    yield return null;
                }
                HideTelegraphs();
            }

            // 네 번의 낙뢰는 한 번의 공격이라 대상당 1회만 맞는다.
            _hit.Clear();
            for (int i = 0; i < _braziers.Length; i++)
            {
                if (_braziers[i] == null) continue;
                Vector3 center = Ground(_braziers[i].position);
                if (_boltPool != null) _bolts.Add(_boltPool.Rent(center, Quaternion.identity));
                Burn(center, _strikeDamage);
            }

            if (_bolts.Count == 0) yield break;
            yield return new WaitForSeconds(_boltVisualTime);
            ReturnBolts();
        }

        // 불길은 발밑에서 올라오므로 대상 자신의 위치를 피격점으로 넘긴다.
        // HitArea처럼 화로 쪽 표면을 넘기면 방패 검투사가 정면이라 판단해 막아 버린다.
        private void Burn(Vector3 center, int damage)
        {
            int count = Physics.OverlapSphereNonAlloc(center, _radius, _buffer, _targetMask, QueryTriggerInteraction.Ignore);
            for (int i = 0; i < count; i++)
            {
                IDamageable damageable = _buffer[i].GetComponentInParent<IDamageable>();
                if (damageable == null || !_hit.Add(damageable)) continue;

                Component owner = (Component)damageable;
                damageable.TakeDamage(damage, owner.transform.position);
            }
        }

        private static Vector3 Ground(Vector3 position)
        {
            return new Vector3(position.x, 0f, position.z);
        }

        private void HideTelegraphs()
        {
            if (_telegraphs == null) return;
            for (int i = 0; i < _telegraphs.Length; i++)
            {
                if (_telegraphs[i] != null) _telegraphs[i].Hide();
            }
        }

        private void ReturnBolts()
        {
            // 씬 정리 중에는 풀이 먼저 파괴됐을 수 있다.
            if (_boltPool != null)
            {
                for (int i = 0; i < _bolts.Count; i++) _boltPool.Return(_bolts[i]);
            }
            _bolts.Clear();
        }

        private void SetEffects(bool active)
        {
            for (int i = 0; i < _fireEffects.Length; i++)
            {
                if (_fireEffects[i] != null) _fireEffects[i].SetActive(active);
            }
        }
    }
}
