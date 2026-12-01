using BossRaid.Common;
using UnityEngine;

namespace BossRaid.UI
{
    // 미니언 머리 위에 뜨는 작은 HP 바. 다섯 마리 HP를 화면에 고정하면 화면이 가려져서 몸 위에 띄운다.
    public class MinionHealthBar : MonoBehaviour
    {
        [SerializeField] private Health _health;
        // 배경과 같은 폭의 채움 막대. 왼쪽 끝을 고정한 채 폭만 줄인다.
        [SerializeField] private Transform _fill;

        private Transform _camera;
        private Vector3 _fillRestScale, _fillRestPosition;

        private void Awake()
        {
            // 카메라는 바뀌지 않으므로 한 번만 찾아 둔다.
            Camera main = Camera.main;
            if (main != null) _camera = main.transform;
            _fillRestScale = _fill.localScale;
            _fillRestPosition = _fill.localPosition;
        }

        private void OnEnable()
        {
            _health.OnDamaged += HandleDamaged;
        }

        private void OnDisable()
        {
            _health.OnDamaged -= HandleDamaged;
        }

        // Health는 Awake에서 현재 HP를 채우므로, 모든 Awake가 끝난 Start에서 처음 값을 그린다.
        private void Start()
        {
            Refresh();
        }

        private void HandleDamaged(int amount, Vector3 hitPoint)
        {
            Refresh();
        }

        private void Refresh()
        {
            float ratio = (float)_health.Current / _health.Max;
            _fill.localScale = new Vector3(_fillRestScale.x * ratio, _fillRestScale.y, _fillRestScale.z);
            // 가운데 기준으로 줄어들면 양쪽이 같이 줄어 보여서, 줄어든 폭의 절반만큼 왼쪽으로 옮겨 왼쪽 끝을 맞춘다.
            _fill.localPosition = _fillRestPosition + Vector3.left * (_fillRestScale.x * (1f - ratio) * 0.5f);
        }

        // 어느 각도에서 봐도 바가 납작하게 보이지 않도록 카메라와 같은 방향을 바라본다.
        private void LateUpdate()
        {
            if (_camera != null) transform.rotation = _camera.rotation;
        }
    }
}
