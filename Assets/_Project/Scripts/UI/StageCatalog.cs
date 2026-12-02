using System;
using UnityEngine;

namespace BossRaid.UI
{
    // 스테이지 목록. 순서가 곧 해금 순서다.
    [CreateAssetMenu(menuName = "BossRaid/Stage Catalog", fileName = "StageCatalog")]
    public class StageCatalog : ScriptableObject
    {
        [Serializable]
        private class Stage
        {
            [SerializeField] private string _displayName;
            [SerializeField] private string _sceneName;

            public string DisplayName => _displayName;
            public string SceneName => _sceneName;
        }

        [SerializeField] private Stage[] _stages;

        public int Count => _stages.Length;

        public string DisplayName(int index) => _stages[index].DisplayName;

        public string SceneName(int index) => _stages[index].SceneName;

        public int IndexOf(string sceneName)
        {
            for (int i = 0; i < _stages.Length; i++)
            {
                if (_stages[i].SceneName == sceneName) return i;
            }
            return -1;
        }
    }
}
