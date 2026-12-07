using UnityEngine;
using BossRaid.Common;

namespace BossRaid.UI
{
    public class SceneMusic : MonoBehaviour
    {
        [SerializeField] private MusicId _music;

        // 다른 컴포넌트의 Awake가 끝나 MusicPlayer.Instance가 잡힌 뒤에 재생하려고 Start를 쓴다
        private void Start()
        {
            if (MusicPlayer.Instance == null) return;

            MusicPlayer.Instance.Play(_music);
        }
    }
}
