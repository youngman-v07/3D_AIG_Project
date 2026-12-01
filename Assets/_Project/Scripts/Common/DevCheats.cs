using UnityEngine;
using UnityEngine.InputSystem;

namespace BossRaid.Common
{
    // 2페이즈 확인용 개발 전용 치트. 일반(릴리스) 빌드에서는 키 처리 코드가 통째로 빠진다.
    public class DevCheats : MonoBehaviour
    {
        [SerializeField] private bool _cheatsEnabled = true;
        [SerializeField] private Health _bossHealth;
        [SerializeField] private Key _modifierKey = Key.LeftShift;
        [SerializeField] private Key _halfHealthKey = Key.Digit1;
        [SerializeField] private Key _killKey = Key.Digit2;
        [SerializeField, Range(0f, 1f)] private float _halfHealthRatio = 0.5f;

#if UNITY_EDITOR || DEVELOPMENT_BUILD
        private void Update()
        {
            if (!_cheatsEnabled || _bossHealth == null || _bossHealth.IsDead) return;

            Keyboard keyboard = Keyboard.current;
            if (keyboard == null || !keyboard[_modifierKey].isPressed) return;

            if (keyboard[_halfHealthKey].wasPressedThisFrame) CutBossHealth();
            else if (keyboard[_killKey].wasPressedThisFrame) KillBoss();
        }

        // TakeDamage를 거쳐야 OnDamaged·OnDeath가 발생해 HP 바, 페이즈 전환, GameManager가 실제 전투와 똑같이 반응한다.
        private void CutBossHealth()
        {
            int target = Mathf.FloorToInt(_bossHealth.Max * _halfHealthRatio);
            int amount = _bossHealth.Current - target;
            if (amount > 0) _bossHealth.TakeDamage(amount, _bossHealth.transform.position);
        }

        // 소환 페이즈 보호막(강제 무적) 중에도 처치를 확인할 수 있도록 무적을 먼저 푼다.
        private void KillBoss()
        {
            _bossHealth.SetInvincible(false);
            _bossHealth.TakeDamage(_bossHealth.Current, _bossHealth.transform.position);
        }
#endif
    }
}
