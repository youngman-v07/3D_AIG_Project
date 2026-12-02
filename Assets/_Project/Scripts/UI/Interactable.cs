using System;
using TMPro;
using UnityEngine;
using UnityEngine.InputSystem;

namespace BossRaid.UI
{
    // 가까이 가면 안내를 띄우고 키를 누르면 알린다. 개발자 A의 플레이어 코드를 고치지 않으려고 대상 쪽에서 거리와 키를 읽는다.
    public class Interactable : MonoBehaviour
    {
        [SerializeField] private Transform _player;
        [SerializeField] private float _range = 4f;
        [SerializeField] private Key _key = Key.E;
        [SerializeField] private GameObject _prompt;
        [SerializeField] private TMP_Text _promptText;
        [SerializeField] private string _message = "E : 상호작용";
        [SerializeField] private bool _available = true;

        private bool _shown;

        public event Action OnInteracted;

        public void SetAvailable(bool available)
        {
            _available = available;
            if (!available) SetShown(false);
        }

        private void OnDisable()
        {
            SetShown(false);
        }

        private void Update()
        {
            // 일시정지 중에는 반응하지 않는다.
            bool inRange = _available && Time.timeScale > 0f && IsPlayerInRange();
            SetShown(inRange);
            if (!inRange) return;

            Keyboard keyboard = Keyboard.current;
            if (keyboard != null && keyboard[_key].wasPressedThisFrame) OnInteracted?.Invoke();
        }

        private bool IsPlayerInRange()
        {
            Vector3 offset = _player.position - transform.position;
            offset.y = 0f;
            return offset.sqrMagnitude <= _range * _range;
        }

        // 여러 곳이 안내 UI 하나를 함께 쓰므로, 상태가 바뀔 때만 건드려 남이 띄운 안내를 끄지 않는다.
        private void SetShown(bool shown)
        {
            if (_shown == shown) return;

            _shown = shown;
            if (_prompt == null) return;

            if (shown) _promptText.text = _message;
            _prompt.SetActive(shown);
        }

#if UNITY_EDITOR
        private void OnDrawGizmosSelected()
        {
            Gizmos.color = Color.yellow;
            Gizmos.DrawWireSphere(transform.position, _range);
        }
#endif
    }
}
