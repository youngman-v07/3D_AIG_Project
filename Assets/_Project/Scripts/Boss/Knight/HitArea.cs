using System.Collections.Generic;
using BossRaid.Common;
using UnityEngine;

namespace BossRaid.Boss
{
    // 범위 판정. alreadyHit을 공격 한 번 동안 유지하면 대상당 1회 데미지가 지켜진다.
    public static class HitArea
    {
        private const int MaxHits = 8;
        private const float MinSqrDistance = 0.0001f;
        private const float FullAngle = 360f;

        private static readonly Collider[] Buffer = new Collider[MaxHits];

        public static void Circle(Vector3 center, float radius, LayerMask mask, int damage, HashSet<IDamageable> alreadyHit)
        {
            Sector(center, Vector3.forward, radius, FullAngle, mask, damage, alreadyHit);
        }

        public static void Sector(Vector3 origin, Vector3 forward, float radius, float angle, LayerMask mask, int damage,
            HashSet<IDamageable> alreadyHit)
        {
            int count = Physics.OverlapSphereNonAlloc(origin, radius, Buffer, mask, QueryTriggerInteraction.Ignore);
            float halfAngle = angle * 0.5f;
            forward.y = 0f;

            for (int i = 0; i < count; i++)
            {
                Vector3 closest = Buffer[i].ClosestPoint(origin);
                Vector3 flat = closest - origin;
                flat.y = 0f;

                // 공격자 몸 안쪽까지 들어온 대상은 방향이 정해지지 않으므로 맞은 것으로 본다.
                if (angle < FullAngle && flat.sqrMagnitude > MinSqrDistance && Vector3.Angle(forward, flat) > halfAngle) continue;

                IDamageable damageable = Buffer[i].GetComponentInParent<IDamageable>();
                if (damageable == null || !alreadyHit.Add(damageable)) continue;

                damageable.TakeDamage(damage, closest);
            }
        }
    }
}
