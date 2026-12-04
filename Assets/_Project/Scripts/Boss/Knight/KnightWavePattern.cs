using System.Collections;
using System.Collections.Generic;
using BossRaid.Common;
using UnityEngine;

namespace BossRaid.Boss
{
    // 직선 띠를 예고한 뒤 초승달 검기를 날린다. 협공에서도 같은 검기를 쓴다.
    [RequireComponent(typeof(Health))]
    public class KnightWavePattern : GatedPattern
    {
        [SerializeField] private CrescentWave _wavePrefab;
        [SerializeField, Min(1)] private int _poolSize = 3;
        [SerializeField] private float _telegraphTime = 1f;
        // 가까이서 날리면 보고 피할 시간이 없어서, 플레이어가 이만큼 떨어져 있을 때만 고른다.
        [SerializeField, Min(0f)] private float _minRange = 8f;
        [SerializeField] private GroundTelegraph _telegraph;
        [SerializeField] private GameManager _gameManager;

        private readonly Stack<CrescentWave> _pool = new Stack<CrescentWave>();
        private readonly List<CrescentWave> _waves = new List<CrescentWave>();
        private Health _health;
        private KnightMotion _motion;

        public override float MinRange => _minRange;
        public float TelegraphTime => _telegraphTime;

        private void Awake()
        {
            _health = GetComponent<Health>();
            _motion = GetComponent<KnightMotion>();
            for (int i = 0; i < _poolSize; i++)
            {
                CrescentWave wave = Instantiate(_wavePrefab);
                wave.gameObject.SetActive(false);
                _waves.Add(wave);
                _pool.Push(wave);
            }
        }

        // 컨트롤러는 실행 중인 패턴만 취소하므로, 이미 날아간 검기는 전투가 끝날 때 직접 치운다.
        private void OnEnable()
        {
            _health.OnDeath += ClearProjectiles;
            _gameManager.OnGameEnded += HandleGameEnded;
        }

        private void OnDisable()
        {
            _health.OnDeath -= ClearProjectiles;
            _gameManager.OnGameEnded -= HandleGameEnded;
        }

        public override IEnumerator Execute(Transform target)
        {
            yield return Gate.Acquire(this);
            yield return FireWave(target);
            Gate.Release(this);
        }

        // 협공은 자기가 잡은 잠금 안에서 쏘므로 여기서는 잠금을 다루지 않는다.
        public IEnumerator FireWave(Transform target)
        {
            FaceFlat(target.position);
            Vector3 origin = GroundPosition;
            Vector3 direction = transform.forward;

            _motion.Windup(KnightAction.Wave, 0, _telegraphTime);
            _telegraph.ShowStrip(origin, direction, _wavePrefab.Width, _wavePrefab.MeasureLength(origin, direction));
            yield return _telegraph.Fill(_telegraphTime);

            _motion.Strike();
            _telegraph.Hide();
            // 풀이 비면 쏘지 않는다. 동시에 날아가는 검기가 풀 크기를 넘지 않게 _poolSize를 정한다.
            if (_pool.Count > 0) _pool.Pop().Launch(origin, direction, ReturnToPool);
        }

        public void ClearProjectiles()
        {
            foreach (CrescentWave wave in _waves)
            {
                if (wave != null) wave.Recall();
            }
        }

        protected override void Cleanup()
        {
            _telegraph.Hide();
            _motion.Rest();
            ClearProjectiles();
        }

        private void HandleGameEnded(bool won)
        {
            ClearProjectiles();
        }

        private void ReturnToPool(CrescentWave wave)
        {
            _pool.Push(wave);
        }
    }
}
