using BossRaid.Player;
using UnityEngine;
using UnityEngine.UI;

namespace BossRaid.UI
{
    public class FlaskChargeDisplay : MonoBehaviour
    {
        [SerializeField] private PlayerFlask _flask;
        // 최대 횟수가 인스펙터에서 바뀌어도 아이콘을 다시 만들지 않도록, 남는 아이콘은 숨긴다.
        [SerializeField] private Image[] _chargeIcons;
        [SerializeField] private Color _fullColor = new Color(0.85f, 0.25f, 0.2f, 1f);
        [SerializeField] private Color _emptyColor = new Color(0.2f, 0.2f, 0.2f, 0.6f);
        // 유리병 그림이 있으면 색 대신 그림을 바꾼다. 그림 자체에 색이 있어 틴트는 흰색으로 둔다.
        [SerializeField] private Sprite _fullSprite;
        [SerializeField] private Sprite _emptySprite;

        private void OnEnable()
        {
            _flask.OnChargesChanged += HandleChargesChanged;
        }

        private void OnDisable()
        {
            _flask.OnChargesChanged -= HandleChargesChanged;
        }

        // PlayerFlask는 Awake에서 횟수를 채우므로, 모든 Awake가 끝난 Start에서 처음 값을 그린다.
        private void Start()
        {
            Refresh(_flask.Charges, _flask.MaxCharges);
        }

        private void HandleChargesChanged(int charges, int maxCharges)
        {
            Refresh(charges, maxCharges);
        }

        private void Refresh(int charges, int maxCharges)
        {
            for (int i = 0; i < _chargeIcons.Length; i++)
            {
                Image icon = _chargeIcons[i];
                icon.enabled = i < maxCharges;
                bool full = i < charges;
                if (_fullSprite != null && _emptySprite != null)
                {
                    icon.sprite = full ? _fullSprite : _emptySprite;
                    icon.color = Color.white;
                }
                else
                {
                    icon.color = full ? _fullColor : _emptyColor;
                }
            }
        }
    }
}
