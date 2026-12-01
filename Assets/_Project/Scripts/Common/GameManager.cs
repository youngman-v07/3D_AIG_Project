using System;
using System.Collections;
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
        // 보스가 쓰러지는 모습(Death 모션 2.5초)을 다 보여 주고, 쓰러진 채 승리를 음미할 시간(약 5초)을 둔 뒤 결과 화면을 띄운다.
        [SerializeField] private float _bossDeathDelay = 7.5f;

        // 결과 화면이 아직 안 떴어도 승패가 정해진 순간 true가 된다. 그 사이 플레이어가 죽어도 결과가 바뀌지 않는다.
        public bool IsGameOver { get; private set; }

        private bool _resultShown;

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
            // 쓰러지는 연출 도중에 재시작되지 않도록 결과 화면이 뜬 뒤에만 받는다.
            if (!_resultShown) return;

            Keyboard keyboard = Keyboard.current;
            if (keyboard != null && keyboard[_restartKey].wasPressedThisFrame) Restart();
        }

        private void HandlePlayerDeath()
        {
            EndGame(false);
        }

        private void HandleBossDeath()
        {
            if (IsGameOver) return;

            IsGameOver = true;
            StartCoroutine(ShowResultAfter(true, _bossDeathDelay));
        }

        // 같은 프레임에 둘 다 죽는 경우처럼 결과가 두 번 나지 않도록 먼저 끝난 쪽만 인정한다.
        private void EndGame(bool won)
        {
            if (IsGameOver) return;

            IsGameOver = true;
            ShowResult(won);
        }

        // 일시정지 중에는 연출도 멈추므로, 결과 화면도 게임 시간 기준으로 기다린다.
        private IEnumerator ShowResultAfter(bool won, float delay)
        {
            yield return new WaitForSeconds(delay);
            ShowResult(won);
        }

        private void ShowResult(bool won)
        {
            _resultShown = true;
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
