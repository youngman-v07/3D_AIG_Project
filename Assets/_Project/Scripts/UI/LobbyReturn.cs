using UnityEngine;
using UnityEngine.SceneManagement;

namespace BossRaid.UI
{
    // 결과 화면과 대기실 일시정지 메뉴의 이동 버튼. 대기실에는 GameManager가 없어서 따로 둔다.
    public class LobbyReturn : MonoBehaviour
    {
        [SerializeField] private string _lobbySceneName = "Scene_Lobby";
        [SerializeField] private string _titleSceneName = "Scene_Title";

        public void GoToLobby()
        {
            Load(_lobbySceneName);
        }

        public void GoToTitle()
        {
            Load(_titleSceneName);
        }

        // 일시정지한 채 씬을 옮기면 멈춘 시간이 다음 씬까지 남는다.
        private static void Load(string sceneName)
        {
            Time.timeScale = 1f;
            SceneManager.LoadScene(sceneName);
        }
    }
}
