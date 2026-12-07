using System;
using System.Collections.Generic;
using UnityEngine;

namespace BossRaid.Common
{
    [CreateAssetMenu(menuName = "BossRaid/Sound Library")]
    public class SoundLibrary : ScriptableObject
    {
        [Serializable]
        private class Entry
        {
            [SerializeField] private SoundId _id;
            [SerializeField] private AudioClip[] _clips;
            [SerializeField] private float _volume = 1f;
            [SerializeField] private Vector2 _pitchRange = new Vector2(0.95f, 1.05f);

            public SoundId Id => _id;
            public AudioClip[] Clips => _clips;
            public float Volume => _volume;
            public Vector2 PitchRange => _pitchRange;
        }

        [SerializeField] private Entry[] _entries;

        // 인스펙터 편집 후 재빌드되도록 OnValidate에서 버린다
        private Dictionary<SoundId, Entry> _map;

        private void OnEnable()
        {
            BuildMap();
        }

        private void OnValidate()
        {
            _map = null;
        }

        public bool TryGet(SoundId id, out AudioClip clip, out float volume, out float pitch)
        {
            clip = null;
            volume = 0f;
            pitch = 1f;

            if (_map == null) BuildMap();
            if (!_map.TryGetValue(id, out Entry entry)) return false;

            AudioClip[] clips = entry.Clips;
            if (clips == null || clips.Length == 0) return false;

            // 같은 소리가 연달아 나도 클립이 반복돼 들리지 않도록 시작 위치를 무작위로 잡는다
            int start = UnityEngine.Random.Range(0, clips.Length);
            for (int i = 0; i < clips.Length; i++)
            {
                AudioClip candidate = clips[(start + i) % clips.Length];
                if (candidate == null) continue;

                clip = candidate;
                volume = entry.Volume;
                pitch = UnityEngine.Random.Range(entry.PitchRange.x, entry.PitchRange.y);
                return true;
            }

            return false;
        }

        private void BuildMap()
        {
            _map = new Dictionary<SoundId, Entry>();
            if (_entries == null) return;

            // 같은 id가 두 번 들어가도 예외 없이 처음 항목을 쓴다
            foreach (Entry entry in _entries)
            {
                if (!_map.ContainsKey(entry.Id)) _map.Add(entry.Id, entry);
            }
        }
    }
}
