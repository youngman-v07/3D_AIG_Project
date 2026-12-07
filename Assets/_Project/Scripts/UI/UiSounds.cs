using UnityEngine;
using BossRaid.Common;

namespace BossRaid.UI
{
    // Button.onClick에 인스펙터로 연결해서 쓰기 위해 public 메서드로 둔다
    public class UiSounds : MonoBehaviour
    {
        public void PlayConfirm() => Play(SoundId.UiConfirm);

        public void PlaySelect() => Play(SoundId.UiSelect);

        public void PlayHover() => Play(SoundId.UiHover);

        public void PlayCancel() => Play(SoundId.UiCancel);

        public void PlayPauseOpen() => Play(SoundId.UiPauseOpen);

        public void PlayPauseClose() => Play(SoundId.UiPauseClose);

        public void PlayUnlock() => Play(SoundId.UiUnlock);

        public void PlayResult() => Play(SoundId.UiResult);

        public void PlayStepDone() => Play(SoundId.UiStepDone);

        private void Play(SoundId id)
        {
            if (AudioManager.Instance == null) return;

            AudioManager.Instance.Play(id);
        }
    }
}
