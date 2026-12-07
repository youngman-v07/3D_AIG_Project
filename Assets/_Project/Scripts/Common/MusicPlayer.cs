using System.Collections;
using UnityEngine;

namespace BossRaid.Common
{
    public class MusicPlayer : MonoBehaviour
    {
        // 옵션 메뉴의 다른 설정(Options.*)과 달리 접두어가 다른 키지만, 기존 키는 건드리지 않고 BGM 전용으로 추가했다
        private const string VolumeKey = "BossRaid.MusicVolume";
        private const int SourceCount = 2;

        [SerializeField] private MusicLibrary _library;
        [SerializeField, Min(0.1f)] private float _fadeSeconds = 1.5f;
        [SerializeField, Range(0f, 1f)] private float _volume = 0.6f;

        private AudioSource[] _sources;
        // 크로스페이드 진행도(0~1). 실제 음량은 level * MusicVolume
        private readonly float[] _levels = new float[SourceCount];
        private Coroutine _fade;
        private MusicId _currentId;
        private bool _currentIntense;
        private int _activeIndex;

        public static MusicPlayer Instance { get; private set; }

        public float MusicVolume
        {
            get => _volume;
            set
            {
                _volume = Mathf.Clamp01(value);
                // 슬라이더를 끄는 동안 디스크 쓰기가 매번 일어나지 않도록 저장은 SaveVolume/OnDisable에서 한다
                PlayerPrefs.SetFloat(VolumeKey, _volume);
                ApplyVolumes();
            }
        }

        private void Awake()
        {
            // 저장값이 없으면 인스펙터 초기값을 그대로 쓴다
            if (PlayerPrefs.HasKey(VolumeKey)) _volume = Mathf.Clamp01(PlayerPrefs.GetFloat(VolumeKey));

            _sources = new AudioSource[SourceCount];
            for (int i = 0; i < SourceCount; i++)
            {
                GameObject child = new GameObject("MusicSource");
                child.transform.SetParent(transform, false);
                AudioSource source = child.AddComponent<AudioSource>();
                source.playOnAwake = false;
                source.spatialBlend = 0f;
                source.volume = 0f;
                _sources[i] = source;
            }
        }

        private void OnEnable()
        {
            Instance = this;
        }

        private void OnDisable()
        {
            if (Instance == this) Instance = null;

            SaveVolume();

            if (_fade != null)
            {
                StopCoroutine(_fade);
                _fade = null;
            }
        }

        public void Play(MusicId id, bool intense = false)
        {
            if (id == MusicId.None)
            {
                Stop(_fadeSeconds);
                return;
            }

            if (_sources == null || _library == null) return;
            if (id == _currentId && intense == _currentIntense) return;
            if (!_library.TryGet(id, intense, out AudioClip clip)) return;

            // 같은 곡의 강도만 바뀌면 이어서 들리도록 현재 재생 위치를 넘겨받는다
            bool sameSong = id == _currentId;
            _currentId = id;
            _currentIntense = intense;

            // 전환 중 재요청: 같은 곡이 아직 남아 있으면 되살리고, 아니면 더 작게 들리는 쪽을 새 곡이 넘겨받는다
            int incoming = FindSourceWithClip(clip);
            if (incoming < 0)
            {
                incoming = _levels[0] <= _levels[1] ? 0 : 1;
                if (_levels[0] == _levels[1]) incoming = 1 - _activeIndex;

                AudioSource source = _sources[incoming];
                source.Stop();
                source.clip = clip;
                source.loop = !IsStinger(id);
                _levels[incoming] = 0f;
                ApplyVolumes();
                source.Play();

                AudioSource current = _sources[_activeIndex];
                if (sameSong && current != source && current.isPlaying && current.clip != null)
                {
                    source.timeSamples = Mathf.Clamp(current.timeSamples, 0, clip.samples - 1);
                }
            }

            _activeIndex = incoming;
            StartFade(incoming, _fadeSeconds);
        }

        public void SaveVolume()
        {
            PlayerPrefs.Save();
        }

        public void Stop(float fadeSeconds)
        {
            _currentId = MusicId.None;
            _currentIntense = false;
            if (_sources == null) return;

            StartFade(-1, fadeSeconds);
        }

        private static bool IsStinger(MusicId id)
        {
            return id == MusicId.Victory || id == MusicId.Defeat;
        }

        private int FindSourceWithClip(AudioClip clip)
        {
            for (int i = 0; i < SourceCount; i++)
            {
                if (_sources[i].clip == clip && _sources[i].isPlaying) return i;
            }

            return -1;
        }

        private void StartFade(int incoming, float seconds)
        {
            if (_fade != null) StopCoroutine(_fade);
            _fade = StartCoroutine(Fade(incoming, seconds));
        }

        // 일시정지 메뉴가 timeScale을 0으로 만들어도 페이드가 멈추지 않도록 unscaled 시간을 쓴다
        private IEnumerator Fade(int incoming, float seconds)
        {
            float[] from = { _levels[0], _levels[1] };
            float duration = Mathf.Max(0f, seconds);
            float elapsed = 0f;

            while (elapsed < duration)
            {
                elapsed += Time.unscaledDeltaTime;
                float t = Mathf.Clamp01(elapsed / duration);
                for (int i = 0; i < SourceCount; i++)
                {
                    _levels[i] = Mathf.Lerp(from[i], i == incoming ? 1f : 0f, t);
                }
                ApplyVolumes();
                yield return null;
            }

            for (int i = 0; i < SourceCount; i++)
            {
                _levels[i] = i == incoming ? 1f : 0f;
                if (i == incoming) continue;

                _sources[i].Stop();
                _sources[i].clip = null;
            }
            ApplyVolumes();
            _fade = null;
        }

        private void ApplyVolumes()
        {
            if (_sources == null) return;

            for (int i = 0; i < SourceCount; i++)
            {
                _sources[i].volume = _levels[i] * _volume;
            }
        }
    }
}
