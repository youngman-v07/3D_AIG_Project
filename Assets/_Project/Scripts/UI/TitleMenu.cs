using UnityEngine;
using UnityEngine.SceneManagement;

namespace BossRaid.UI
{
    public class TitleMenu : MonoBehaviour
    {
        // Scene_Arena가 생기면 인스펙터에서 바꾼다.
        [SerializeField] private string _battleSceneName = "Scene_BossTest";

        // 전투 중 잠긴 커서나 멈춘 시간이 그대로 넘어올 수 있어 타이틀에서 되돌린다.
        private void Start()
        {
            Cursor.lockState = CursorLockMode.None;
            Cursor.visible = true;
            Time.timeScale = 1f;
        }

        public void StartGame()
        {
            SceneManager.LoadScene(_battleSceneName);
        }

        public void QuitGame()
        {
            // 에디터에서는 Application.Quit이 무시되어 종료 버튼을 확인할 수 없으므로 재생만 멈춘다.
#if UNITY_EDITOR
            UnityEditor.EditorApplication.isPlaying = false;
#else
            Application.Quit();
#endif
        }
    }
}
