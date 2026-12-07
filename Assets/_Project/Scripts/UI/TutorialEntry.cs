using UnityEngine;
using UnityEngine.SceneManagement;

namespace BossRaid.UI
{
    // 타이틀의 시작 버튼 앞에서 튜토리얼 여부를 묻는다. 전투 진입 흐름은 TitleMenu가 그대로 맡는다.
    public class TutorialEntry : MonoBehaviour
    {
        [SerializeField] private GameObject _promptPanel;
        [SerializeField] private TitleMenu _titleMenu;
        [SerializeField] private string _tutorialSceneName = "Scene_Tutorial";

        public void OnStartPressed()
        {
            if (TutorialProgress.IsDone || _promptPanel == null)
            {
                StartBattle();
                return;
            }

            _promptPanel.SetActive(true);
        }

        public void LoadTutorial()
        {
            SceneManager.LoadScene(_tutorialSceneName);
        }

        public void SkipTutorial()
        {
            TutorialProgress.MarkDone();
            if (_promptPanel != null) _promptPanel.SetActive(false);
            StartBattle();
        }

        private void StartBattle()
        {
            if (_titleMenu != null) _titleMenu.StartGame();
        }
    }
}
