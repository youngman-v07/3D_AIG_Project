using System;
using System.Collections;
using UnityEngine;

namespace BossRaid.UI
{
    // 화면을 어둡게 한 뒤 씬을 옮긴다.
    public class ScreenFade : MonoBehaviour
    {
        [SerializeField] private CanvasGroup _group;
        [SerializeField] private float _duration = 0.8f;

        // 씬을 옮기기 전까지 true로 남아, 연타해도 한 번만 실행된다.
        public bool IsBusy { get; private set; }

        private void Awake()
        {
            _group.alpha = 0f;
            _group.blocksRaycasts = false;
        }

        public void FadeOutThen(Action action)
        {
            if (IsBusy) return;

            IsBusy = true;
            StartCoroutine(FadeOut(action));
        }

        private IEnumerator FadeOut(Action action)
        {
            // 어두워지는 동안 버튼이 다시 눌리지 않게 막는다.
            _group.blocksRaycasts = true;
            float elapsed = 0f;
            while (elapsed < _duration)
            {
                // 일시정지를 걸어도 이동이 중간에 멈추지 않도록 실제 시간으로 센다.
                elapsed += Time.unscaledDeltaTime;
                _group.alpha = Mathf.Clamp01(elapsed / _duration);
                yield return null;
            }
            _group.alpha = 1f;
            action();
        }
    }
}
