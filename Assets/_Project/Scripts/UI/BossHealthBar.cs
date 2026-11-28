using BossRaid.Common;
using UnityEngine;

namespace BossRaid.UI
{
    public class BossHealthBar : MonoBehaviour
    {
        [SerializeField] private Health _bossHealth;
        // 채움 이미지의 오른쪽 앵커를 HP 비율만큼 옮긴다. 스프라이트 없이도 줄어드는 바를 만들 수 있다.
        [SerializeField] private RectTransform _fill;

        private void OnEnable()
        {
            _bossHealth.OnDamaged += HandleDamaged;
        }

        private void OnDisable()
        {
            _bossHealth.OnDamaged -= HandleDamaged;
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
            float ratio = (float)_bossHealth.Current / _bossHealth.Max;
            _fill.anchorMax = new Vector2(ratio, _fill.anchorMax.y);
        }
    }
}
