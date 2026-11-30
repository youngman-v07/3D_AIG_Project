using System;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;

namespace BossRaid.Common
{
    public class GameManager : MonoBehaviour
    {
        [SerializeField] private Health _playerHealth;
        [SerializeField] private Health _bossHealth;
        [SerializeField] private Key _restartKey = Key.R;
        [SerializeField] private string _titleSceneName = "Scene_Title";

        public bool IsGameOver { get; private set; }

        // true면 승리, false면 패배. 결과 화면과 보스·플레이어가 각자 구독해 반응한다.
        public event Action<bool> OnGameEnded;

        private void OnEnable()
        {
            _playerHealth.OnDeath += HandlePlayerDeath;
            _bossHealth.OnDeath += HandleBossDeath;
        }

        private void OnDisable()
        {
            _playerHealth.OnDeath -= HandlePlayerDeath;
            _bossHealth.OnDeath -= HandleBossDeath;
        }

        private void Update()
        {
            if (!IsGameOver) return;

            Keyboard keyboard = Keyboard.current;
            if (keyboard != null && keyboard[_restartKey].wasPressedThisFrame) Restart();
        }

        private void HandlePlayerDeath()
        {
            EndGame(false);
        }

        private void HandleBossDeath()
        {
            EndGame(true);
        }

        // 같은 프레임에 둘 다 죽는 경우처럼 결과가 두 번 나지 않도록 먼저 끝난 쪽만 인정한다.
        private void EndGame(bool won)
        {
            if (IsGameOver) return;

            IsGameOver = true;
            OnGameEnded?.Invoke(won);
        }

        public void Restart()
        {
            // 히트스톱이나 일시정지 도중에 씬을 다시 불러오면 바뀐 timeScale이 다음 판까지 남아서 되돌린다.
            Time.timeScale = 1f;
            SceneManager.LoadScene(SceneManager.GetActiveScene().buildIndex);
        }

        public void GoToTitle()
        {
            Time.timeScale = 1f;
            SceneManager.LoadScene(_titleSceneName);
        }
    }
}
