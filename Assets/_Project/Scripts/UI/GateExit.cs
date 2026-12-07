using BossRaid.Common;
using UnityEngine;

namespace BossRaid.UI
{
    // 아레나 문 하나의 출구. 문이 다 열린 뒤에만 나갈 수 있다.
    public class GateExit : MonoBehaviour
    {
        [SerializeField] private StageGates _gates;
        [SerializeField] private Interactable _interactable;
        [SerializeField] private ScreenFade _fade;
        [SerializeField] private GameManager _gameManager;

        private void Awake()
        {
            _interactable.SetAvailable(false);
        }

        private void OnEnable()
        {
            _gates.OnOpened += HandleOpened;
            _interactable.OnInteracted += Leave;
        }

        private void OnDisable()
        {
            _gates.OnOpened -= HandleOpened;
            _interactable.OnInteracted -= Leave;
        }

        private void HandleOpened()
        {
            _interactable.SetAvailable(true);
        }

        private void Leave()
        {
            _interactable.SetAvailable(false);
            _fade.FadeOutThen(_gameManager.GoToTitle);
        }
    }
}
