using System;
using System.Collections.Generic;
using UnityEngine;

namespace BossRaid.Common
{
    [CreateAssetMenu(menuName = "BossRaid/Music Library")]
    public class MusicLibrary : ScriptableObject
    {
        [Serializable]
        private class Entry
        {
            [SerializeField] private MusicId _id;
            [SerializeField] private AudioClip _clip;
            [SerializeField] private AudioClip _intenseClip;

            public MusicId Id => _id;
            public AudioClip Clip => _clip;
            public AudioClip IntenseClip => _intenseClip;
        }

        [SerializeField] private Entry[] _entries;

        // 인스펙터 편집 후 재빌드되도록 OnValidate에서 버린다
        private Dictionary<MusicId, Entry> _map;

        private void OnEnable()
        {
            BuildMap();
        }

        private void OnValidate()
        {
            _map = null;
        }

        public bool TryGet(MusicId id, bool intense, out AudioClip clip)
        {
            clip = null;

            if (_map == null) BuildMap();
            if (!_map.TryGetValue(id, out Entry entry)) return false;

            // 격렬 버전이 없는 곡도 있어서, 없으면 기본 곡으로 대신한다
            clip = intense && entry.IntenseClip != null ? entry.IntenseClip : entry.Clip;
            return clip != null;
        }

        private void BuildMap()
        {
            _map = new Dictionary<MusicId, Entry>();
            if (_entries == null) return;

            // 같은 id가 두 번 들어가도 예외 없이 처음 항목을 쓴다
            foreach (Entry entry in _entries)
            {
                if (entry != null && !_map.ContainsKey(entry.Id)) _map.Add(entry.Id, entry);
            }
        }
    }
}
