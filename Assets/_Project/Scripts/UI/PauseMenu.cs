using BossRaid.Common;
using UnityEngine;
using UnityEngine.Events;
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
        // 연결하면 결과 화면이 실제로 떠 있을 때만 일시정지를 막는다. 승리 후 문까지 걷는 동안에도 쓸 수 있어야 한다.
        [SerializeField] private ResultScreen _resultScreen;
        // 대기실에서만 쓴다.
        [SerializeField] private StageSelectPanel _selectPanel;

        // 효과음처럼 메뉴가 열고 닫히는 순간에 맞춰 장면에서 연결할 반응용.
        [SerializeField] private UnityEvent _onPaused;
        [SerializeField] private UnityEvent _onResumed;

        private bool _isPaused;

        private void Awake()
        {
            _panel.SetActive(false);
            _optionsPanel.SetActive(false);
        }

        private void Update()
        {
            if (IsBlocked()) return;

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

        // 대기실에는 GameManager가 없다.
        private bool IsBlocked()
        {
            if (_selectPanel != null && _selectPanel.BlocksPause) return true;
            if (_resultScreen != null) return _resultScreen.IsShowing;
            return _gameManager != null && _gameManager.IsGameOver;
        }

        public void Pause()
        {
            // 컴포넌트를 먼저 꺼야 한다. 히트스톱 중이면 PlayerCombat이 꺼지면서 timeScale을 1로 되돌리기 때문이다.
            _inputLock.Lock();
            Time.timeScale = 0f;
            _panel.SetActive(true);
            _isPaused = true;
            _onPaused?.Invoke();
        }

        public void Resume()
        {
            _optionsPanel.SetActive(false);
            _panel.SetActive(false);
            Time.timeScale = 1f;
            _inputLock.Unlock();
            _isPaused = false;
            _onResumed?.Invoke();
        }
    }
}
