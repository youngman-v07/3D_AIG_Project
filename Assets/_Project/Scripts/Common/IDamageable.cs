using UnityEngine;

namespace BossRaid.Common
{
    public interface IDamageable
    {
        void TakeDamage(int amount, Vector3 hitPoint);
    }
}
