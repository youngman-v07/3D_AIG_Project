using UnityEngine;

namespace BossRaid.Common
{
    public class AudioManager : MonoBehaviour
    {
        [SerializeField] private SoundLibrary _library;
        [SerializeField, Min(1)] private int _poolSize = 16;
        [SerializeField] private float _spatialBlend = 0.8f;

        private AudioSource[] _sources;
        private int _cursor;

        private static AudioManager _persistent;

        private bool _isDuplicate;

        public static AudioManager Instance { get; private set; }

        private void Awake()
        {
            // 버튼 클릭음이 씬 전환에 잘리지 않도록 첫 매니저를 씬 간에 유지한다
            if (_persistent != null && _persistent != this)
            {
                _isDuplicate = true;
                Destroy(gameObject);
                return;
            }

            _persistent = this;
            // DontDestroyOnLoad는 루트 오브젝트에만 적용된다
            if (transform.parent != null) transform.SetParent(null);
            DontDestroyOnLoad(gameObject);

            _sources = new AudioSource[Mathf.Max(1, _poolSize)];
            for (int i = 0; i < _sources.Length; i++)
            {
                GameObject child = new GameObject("Source");
                child.transform.SetParent(transform, false);
                AudioSource source = child.AddComponent<AudioSource>();
                source.playOnAwake = false;
                _sources[i] = source;
            }
        }

        private void OnEnable()
        {
            // 파괴 예정인 중복 매니저가 살아남은 Instance를 덮어쓰지 않게 한다
            if (_isDuplicate) return;
            Instance = this;
        }

        private void OnDisable()
        {
            if (Instance == this) Instance = null;
        }

        private void OnDestroy()
        {
            if (_persistent == this) _persistent = null;
        }

        public void Play(SoundId id)
        {
            AudioSource source = Prepare(id);
            if (source == null) return;

            source.spatialBlend = 0f;
            source.Play();
        }

        public void Play(SoundId id, Vector3 position)
        {
            AudioSource source = Prepare(id);
            if (source == null) return;

            source.transform.position = position;
            source.spatialBlend = _spatialBlend;
            source.Play();
        }

        private AudioSource Prepare(SoundId id)
        {
            if (_library == null || _sources == null) return null;
            if (!_library.TryGet(id, out AudioClip clip, out float volume, out float pitch)) return null;

            AudioSource source = AcquireSource();
            source.clip = clip;
            source.volume = volume;
            source.pitch = pitch;
            return source;
        }

        // 풀이 가득 차면 가장 오래 재생된 소스를 끊어 새 소리를 우선한다
        private AudioSource AcquireSource()
        {
            int count = _sources.Length;
            for (int i = 0; i < count; i++)
            {
                int index = (_cursor + i) % count;
                if (_sources[index].isPlaying) continue;

                _cursor = (index + 1) % count;
                return _sources[index];
            }

            int oldest = 0;
            float oldestTime = -1f;
            for (int i = 0; i < count; i++)
            {
                if (_sources[i].time <= oldestTime) continue;

                oldestTime = _sources[i].time;
                oldest = i;
            }

            _cursor = (oldest + 1) % count;
            return _sources[oldest];
        }
    }
}
