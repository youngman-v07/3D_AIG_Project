using UnityEngine;

namespace BossRaid.Boss
{
    // 늑대 머리 위의 기절 누적 게이지. 몸에 가려지지 않게 작은 막대로 띄운다.
    public class WolfStaggerGauge : MonoBehaviour
    {
        [SerializeField] private WolfCompanion _wolf;
        // 배경과 같은 폭의 채움 막대. 왼쪽 끝을 고정한 채 폭만 늘린다.
        [SerializeField] private Transform _fill;

        private Transform _camera;
        private Vector3 _fillFullScale, _fillFullPosition;

        private void Awake()
        {
            // 카메라는 바뀌지 않으므로 한 번만 찾아 둔다.
            Camera main = Camera.main;
            if (main != null) _camera = main.transform;
            _fillFullScale = _fill.localScale;
            _fillFullPosition = _fill.localPosition;
            SetRatio(0f);
        }

        private void OnEnable()
        {
            _wolf.OnStaggerGaugeChanged += SetRatio;
        }

        private void OnDisable()
        {
            _wolf.OnStaggerGaugeChanged -= SetRatio;
        }

        private void SetRatio(float ratio)
        {
            _fill.localScale = new Vector3(_fillFullScale.x * ratio, _fillFullScale.y, _fillFullScale.z);
            _fill.localPosition = _fillFullPosition + Vector3.left * (_fillFullScale.x * (1f - ratio) * 0.5f);
        }

        // 어느 각도에서 봐도 막대가 납작하게 보이지 않도록 카메라와 같은 방향을 바라본다.
        private void LateUpdate()
        {
            if (_camera != null) transform.rotation = _camera.rotation;
        }
    }
}
