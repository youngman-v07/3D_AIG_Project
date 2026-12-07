using UnityEngine;
using BossRaid.Common;

namespace BossRaid.UI
{
    // 체력이 가득 차 있으면 물약을 마실 수 없어서, 물약 단계가 시작될 때 조금 깎는다.
    public class TutorialWound : MonoBehaviour
    {
        [SerializeField] private Health _target;
        [SerializeField] private int _damage = 30;

        public void Apply()
        {
            if (_target == null) return;

            // 튜토리얼 중에 죽지 않도록 최소 1은 남긴다.
            int amount = Mathf.Min(_damage, _target.Current - 1);
            if (amount <= 0) return;
            _target.TakeDamage(amount, _target.transform.position);
        }
    }
}
