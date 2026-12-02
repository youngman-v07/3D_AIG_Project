using BossRaid.Common;
using UnityEngine;
using UnityEngine.UI;

namespace BossRaid.UI
{
    // 패널을 끄면 이 컴포넌트까지 꺼져 이벤트 구독이 풀리므로, 패널이 아닌 부모(Canvas)에 붙인다.
    public class ResultScreen : MonoBehaviour
    {
        [SerializeField] private GameManager _gameManager;
        [SerializeField] private PlayerInputLock _inputLock;
        [SerializeField] private GameObject _panel;
        [SerializeField] private Text _resultText;
        [SerializeField] private string _winMessage = "승리";
        [SerializeField] private string _loseMessage = "패배";
        // 승리하면 아레나 문으로 나가는 씬에서는 끈다.
        [SerializeField] private bool _showOnWin = true;

        public bool IsShowing => _panel.activeSelf;

        private void Awake()
        {
            _panel.SetActive(false);
        }

        private void OnEnable()
        {
            _gameManager.OnGameEnded += Show;
        }

        private void OnDisable()
        {
            _gameManager.OnGameEnded -= Show;
        }

        private void Show(bool won)
        {
            if (won && !_showOnWin) return;

            // 입력을 막지 않으면 A의 카메라가 버튼 클릭을 받아 커서를 다시 잠가 버튼을 누를 수 없다.
            _inputLock.Lock();
            _resultText.text = won ? _winMessage : _loseMessage;
            _panel.SetActive(true);
        }
    }
}
