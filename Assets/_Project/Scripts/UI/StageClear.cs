using BossRaid.Common;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace BossRaid.UI
{
    // 이긴 순간 다음 스테이지를 해금한다. 문까지 걷다가 게임을 꺼도 잃지 않게 하기 위함이다.
    public class StageClear : MonoBehaviour
    {
        [SerializeField] private GameManager _gameManager;
        [SerializeField] private StageCatalog _catalog;
        [SerializeField] private BattleTimer _timer;

        private void OnEnable()
        {
            _gameManager.OnGameEnded += HandleGameEnded;
        }

        private void OnDisable()
        {
            _gameManager.OnGameEnded -= HandleGameEnded;
        }

        private void HandleGameEnded(bool won)
        {
            if (!won) return;

            int index = _catalog.IndexOf(SceneManager.GetActiveScene().name);
            if (index >= 0) StageRecords.Add(index, _timer.ElapsedSeconds);
            if (index < 0 || index + 1 >= _catalog.Count) return;

            StageProgress.Unlock(index + 1);
        }
    }
}
