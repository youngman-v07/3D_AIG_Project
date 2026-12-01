using UnityEngine;
using UnityEngine.UI;

namespace BossRaid.UI
{
    // HP·스태미나 바 하나를 그린다. 값은 바깥(이벤트를 구독한 쪽)이 SetRatio로 넣고, 여기서는 연출만 맡는다.
    // 줄어든 만큼 잔상 바가 잠시 남았다가 따라 줄어서, 한 번에 얼마나 깎였는지 읽힌다.
    public class ResourceBar : MonoBehaviour
    {
        // 채움·잔상 모두 오른쪽 앵커를 비율만큼 옮긴다. 스프라이트 Fill 방식과 달리 9-slice가 찌그러지지 않는다.
        [SerializeField] private RectTransform _fill;
        [SerializeField] private Image _fillImage;
        [SerializeField] private RectTransform _trail;
        [SerializeField] private float _trailDelay = 0.4f;
        // 초당 줄어드는 비율(0~1).
        [SerializeField] private float _trailSpeed = 0.6f;
        [SerializeField] private bool _flashOnDecrease = true;
        [SerializeField] private Color _flashColor = Color.white;
        [SerializeField] private float _flashDuration = 0.12f;
        // 이 비율 아래로 내려가면 채움이 맥동한다. 0이면 쓰지 않는다.
        [SerializeField, Range(0f, 1f)] private float _lowThreshold = 0f;
        [SerializeField] private Color _lowPulseColor = new Color(1f, 0.55f, 0.45f);
        [SerializeField] private float _lowPulseRate = 2f;

        private const float TwoPi = Mathf.PI * 2f;

        private Color _baseColor;
        private float _ratio = 1f;
        private float _trailRatio = 1f;
        // 히트스톱이 timeScale을 낮추므로 UI 연출은 실제 시간으로 잰다.
        private float _trailWaitUntil;
        private float _flashUntil;

        private void Awake()
        {
            _baseColor = _fillImage.color;
        }

        public void SetRatio(float ratio)
        {
            ratio = Mathf.Clamp01(ratio);
            if (ratio < _ratio)
            {
                // 연속으로 맞으면 잔상이 처음 맞은 자리에 머물러 깎인 총량이 보이도록, 대기 시간만 다시 센다.
                _trailWaitUntil = Time.unscaledTime + _trailDelay;
                if (_flashOnDecrease) _flashUntil = Time.unscaledTime + _flashDuration;
            }
            else
            {
                // 회복할 때는 잔상이 의미가 없어서 바로 맞춘다.
                _trailRatio = ratio;
            }
            _ratio = ratio;
            SetAnchor(_fill, _ratio);
            if (_trail != null) SetAnchor(_trail, Mathf.Max(_trailRatio, _ratio));
        }

        // 보스 보호막처럼 상태에 따라 바 색을 바꿀 때 쓴다.
        public void SetBaseColor(Color color)
        {
            _baseColor = color;
            _fillImage.color = color;
        }

        private void Update()
        {
            float now = Time.unscaledTime;
            if (_trail != null && _trailRatio > _ratio && now >= _trailWaitUntil)
            {
                _trailRatio = Mathf.MoveTowards(_trailRatio, _ratio, _trailSpeed * Time.unscaledDeltaTime);
                SetAnchor(_trail, _trailRatio);
            }

            Color color = _baseColor;
            if (_lowThreshold > 0f && _ratio > 0f && _ratio <= _lowThreshold)
            {
                float t = 0.5f + 0.5f * Mathf.Sin(now * _lowPulseRate * TwoPi);
                color = Color.Lerp(_baseColor, _lowPulseColor, t);
            }
            if (now < _flashUntil) color = _flashColor;
            if (_fillImage.color != color) _fillImage.color = color;
        }

        private static void SetAnchor(RectTransform bar, float ratio)
        {
            bar.anchorMax = new Vector2(ratio, bar.anchorMax.y);
        }
    }
}
