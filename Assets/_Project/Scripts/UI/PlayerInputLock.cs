using System.Collections;
using UnityEngine;

namespace BossRaid.UI
{
    // 개발자 A의 플레이어 코드를 고치지 않고 입력을 막기 위해, 입력을 읽는 컴포넌트를 통째로 끈다.
    public class PlayerInputLock : MonoBehaviour
    {
        [SerializeField] private Behaviour[] _playerInputs;

        private Coroutine _unlockRoutine;

        public bool IsLocked { get; private set; }

        public void Lock()
        {
            if (_unlockRoutine != null)
            {
                StopCoroutine(_unlockRoutine);
                _unlockRoutine = null;
            }

            SetInputsEnabled(false);
            Cursor.lockState = CursorLockMode.None;
            Cursor.visible = true;
            IsLocked = true;
        }

        public void Unlock()
        {
            if (_unlockRoutine != null) StopCoroutine(_unlockRoutine);
            _unlockRoutine = StartCoroutine(UnlockNextFrame());
        }

        // 같은 프레임에 켜면 계속하기에 쓴 ESC나 클릭을 A의 카메라·공격 코드가 다시 읽어
        // 커서가 풀리거나 공격이 나가므로, 한 프레임 뒤에 켠다.
        private IEnumerator UnlockNextFrame()
        {
            yield return null;

            SetInputsEnabled(true);
            Cursor.lockState = CursorLockMode.Locked;
            Cursor.visible = false;
            IsLocked = false;
            _unlockRoutine = null;
        }

        private void SetInputsEnabled(bool enabled)
        {
            foreach (Behaviour input in _playerInputs)
            {
                input.enabled = enabled;
            }
        }
    }
}
