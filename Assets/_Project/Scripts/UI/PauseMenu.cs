using BossRaid.Common;
using UnityEngine;
using UnityEngine.InputSystem;

namespace BossRaid.UI
{
    // 패널을 끄면 이 컴포넌트까지 꺼져 ESC를 못 읽으므로, 패널이 아닌 부모(Canvas)에 붙인다.
    public class PauseMenu : MonoBehaviour
    {
        [SerializeField] private GameManager _gameManager;
        [SerializeField] private PlayerInputLock _inputLock;
        [SerializeField] private GameObject _panel;
        [SerializeField] private GameObject _optionsPanel;
        [SerializeField] private Key _pauseKey = Key.Escape;

        private bool _isPaused;

        private void Awake()
        {
            _panel.SetActive(false);
            _optionsPanel.SetActive(false);
        }

        private void Update()
        {
            if (_gameManager.IsGameOver) return;

            Keyboard keyboard = Keyboard.current;
            if (keyboard == null || !keyboard[_pauseKey].wasPressedThisFrame) return;

            if (_optionsPanel.activeSelf)
            {
                _optionsPanel.SetActive(false);
                return;
            }

            if (_isPaused) Resume();
            else Pause();
        }

        public void Pause()
        {
            // 컴포넌트를 먼저 꺼야 한다. 히트스톱 중이면 PlayerCombat이 꺼지면서 timeScale을 1로 되돌리기 때문이다.
            _inputLock.Lock();
            Time.timeScale = 0f;
            _panel.SetActive(true);
            _isPaused = true;
        }

        public void Resume()
        {
            _optionsPanel.SetActive(false);
            _panel.SetActive(false);
            Time.timeScale = 1f;
            _inputLock.Unlock();
            _isPaused = false;
        }
    }
}
