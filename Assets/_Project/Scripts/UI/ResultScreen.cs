using BossRaid.Common;
using UnityEngine;
using UnityEngine.UI;

namespace BossRaid.UI
{
    // 패널을 끄면 이 컴포넌트까지 꺼져 이벤트 구독이 풀리므로, 패널이 아닌 부모(Canvas)에 붙인다.
    public class ResultScreen : MonoBehaviour
    {
        [SerializeField] private GameManager _gameManager;
        [SerializeField] private GameObject _panel;
        [SerializeField] private Text _resultText;
        [SerializeField] private string _winMessage = "승리";
        [SerializeField] private string _loseMessage = "패배";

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
            _resultText.text = won ? _winMessage : _loseMessage;
            _panel.SetActive(true);
        }
    }
}
