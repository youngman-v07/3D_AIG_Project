using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;
using BossRaid.Common;

namespace BossRaid.UI
{
    [RequireComponent(typeof(Slider))]
    public class MusicVolumeSlider : MonoBehaviour, IPointerUpHandler
    {
        [SerializeField] private Slider _slider;

        private void Reset()
        {
            _slider = GetComponent<Slider>();
        }

        // 옵션 창이 열릴 때마다 현재 음량을 보여 주되, 알림 없이 맞춰 불필요한 저장을 막는다
        private void OnEnable()
        {
            if (MusicPlayer.Instance != null) _slider.SetValueWithoutNotify(MusicPlayer.Instance.MusicVolume);
            _slider.onValueChanged.AddListener(SetVolume);
        }

        private void OnDisable()
        {
            _slider.onValueChanged.RemoveListener(SetVolume);
            SaveVolume();
        }

        public void OnPointerUp(PointerEventData eventData)
        {
            SaveVolume();
        }

        private void SetVolume(float value)
        {
            if (MusicPlayer.Instance == null) return;

            MusicPlayer.Instance.MusicVolume = value;
        }

        private void SaveVolume()
        {
            if (MusicPlayer.Instance == null) return;

            MusicPlayer.Instance.SaveVolume();
        }
    }
}
