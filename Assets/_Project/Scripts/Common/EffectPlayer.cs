using UnityEngine;

namespace BossRaid.Common
{
    // 풀링 대상: 타격 이펙트는 프레임마다 반복 재생되므로 미리 만든 인스턴스를 재사용한다
    public class EffectPlayer : MonoBehaviour
    {
        [SerializeField] private ParticleSystem[] _prefabs;
        [SerializeField, Min(1)] private int _poolPerEffect = 6;

        private ParticleSystem[][] _pools;
        private int[] _cursors;

        private void Awake()
        {
            _pools = new ParticleSystem[_prefabs.Length][];
            _cursors = new int[_prefabs.Length];

            for (int i = 0; i < _prefabs.Length; i++)
            {
                if (_prefabs[i] == null) continue;

                ParticleSystem[] pool = new ParticleSystem[_poolPerEffect];
                for (int j = 0; j < pool.Length; j++)
                {
                    ParticleSystem instance = Instantiate(_prefabs[i], transform);
                    instance.gameObject.SetActive(false);
                    pool[j] = instance;
                }
                _pools[i] = pool;
            }
        }

        public void Play(int effectIndex, Vector3 position)
        {
            if (_pools == null || effectIndex < 0 || effectIndex >= _pools.Length) return;

            ParticleSystem[] pool = _pools[effectIndex];
            if (pool == null) return;

            // 비활성(재생 끝난) 인스턴스를 우선 쓰고, 없으면 가장 오래된 것을 다시 쓴다
            int count = pool.Length;
            int start = _cursors[effectIndex];
            int chosen = start;
            for (int i = 0; i < count; i++)
            {
                int index = (start + i) % count;
                if (pool[index].isPlaying) continue;

                chosen = index;
                break;
            }
            _cursors[effectIndex] = (chosen + 1) % count;

            ParticleSystem effect = pool[chosen];
            effect.transform.position = position;
            effect.gameObject.SetActive(true);
            effect.Clear(true);
            effect.Play(true);
        }
    }
}
