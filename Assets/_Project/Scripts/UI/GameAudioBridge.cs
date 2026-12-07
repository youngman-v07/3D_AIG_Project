using BossRaid.Common;
using UnityEngine;

namespace BossRaid.UI
{
    // GameManager·StageGates는 C# 이벤트만 내보내므로, 사운드 쪽 반응을 한곳에서 이어 준다.
    public class GameAudioBridge : MonoBehaviour
    {
        [SerializeField] private GameManager _gameManager;
        [SerializeField] private StageGates _stageGates;

        private void OnEnable()
        {
            if (_gameManager != null) _gameManager.OnGameEnded += HandleGameEnded;
            if (_stageGates != null) _stageGates.OnOpened += HandleGateOpened;
        }

        private void OnDisable()
        {
            if (_gameManager != null) _gameManager.OnGameEnded -= HandleGameEnded;
            if (_stageGates != null) _stageGates.OnOpened -= HandleGateOpened;
        }

        private void HandleGameEnded(bool won)
        {
            // 보스 사망 시 BossMusic이 먼저 페이드아웃을 걸지만, 스팅어는 결과 화면 시점(연출 지연 뒤)에 시작되므로 취소되지 않는다.
            if (MusicPlayer.Instance != null) MusicPlayer.Instance.Play(won ? MusicId.Victory : MusicId.Defeat);
            if (AudioManager.Instance != null) AudioManager.Instance.Play(SoundId.UiResult);
        }

        private void HandleGateOpened()
        {
            if (AudioManager.Instance != null) AudioManager.Instance.Play(SoundId.UiUnlock);
        }
    }
}
