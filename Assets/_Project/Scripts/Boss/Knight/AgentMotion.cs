using System;
using System.Collections;
using System.Collections.Generic;
using BossRaid.Common;
using UnityEngine;
using UnityEngine.AI;

namespace BossRaid.Boss
{
    // 기사·늑대의 여러 공격이 함께 쓰는 도약과 돌진. NavMesh를 벗어나지 않게 에이전트로 움직인다.
    public static class AgentMotion
    {
        // 판정 구의 중심이 바닥에 묻히지 않도록 올리는 높이.
        private const float HitHeight = 1f;

        // 막히지 않으면 max, 막히면 NavMesh 가장자리(벽 앞)까지의 거리.
        public static float DashDistance(NavMeshAgent agent, Vector3 direction, float max)
        {
            // transform은 baseOffset만큼 떠 있을 수 있어서, NavMesh 위의 위치에서 경로를 잰다.
            Vector3 start = agent.nextPosition;
            if (!NavMesh.Raycast(start, start + direction * max, out NavMeshHit hit, NavMesh.AllAreas)) return max;

            Vector3 flat = hit.position - start;
            flat.y = 0f;
            return flat.magnitude;
        }

        // alreadyHit은 돌진 한 번 동안 유지되어 대상당 1회만 데미지가 들어간다.
        public static IEnumerator Dash(NavMeshAgent agent, Vector3 direction, float distance, float speed, float hitRadius,
            LayerMask mask, int damage, HashSet<IDamageable> alreadyHit)
        {
            alreadyHit.Clear();
            float travelled = 0f;
            while (travelled < distance)
            {
                float step = Mathf.Min(speed * Time.deltaTime, distance - travelled);
                agent.Move(direction * step);
                travelled += step;
                HitArea.Circle(agent.transform.position + Vector3.up * HitHeight, hitRadius, mask, damage, alreadyHit);
                yield return null;
            }
        }

        // 포물선으로 뛰어 duration이 끝나는 순간 landing에 닿는다. progress는 예고 채움처럼 시간에 맞춰야 하는 쪽이 받는다.
        public static IEnumerator Leap(NavMeshAgent agent, Vector3 landing, float duration, float height, float restOffset,
            Action<float> progress = null, float takeOffAt = 0f)
        {
            Vector3 start = agent.nextPosition;
            float elapsed = 0f;
            while (elapsed < duration)
            {
                elapsed += Time.deltaTime;
                float t = Mathf.Clamp01(elapsed / duration);
                progress?.Invoke(t);

                // takeOffAt 전까지는 제자리에서 준비 동작을 보여 준다.
                float air = Mathf.InverseLerp(takeOffAt, 1f, t);
                Vector3 desired = Vector3.Lerp(start, landing, air);
                Vector3 step = desired - agent.nextPosition;
                step.y = 0f;
                agent.Move(step);
                agent.baseOffset = restOffset + 4f * height * air * (1f - air);
                yield return null;
            }

            agent.baseOffset = restOffset;
            // 도중에 NavMesh의 구멍(화로 등)에 걸려도 예고한 자리에 내려앉도록 마지막에 맞춘다.
            agent.Warp(landing);
        }

        // 대상 위치를 NavMesh 위의 바닥 지점으로 보정한다. 가까운 NavMesh가 없으면 fallback.
        public static Vector3 OnNavMesh(Vector3 point, float searchRadius, Vector3 fallback)
        {
            point.y = 0f;
            return NavMesh.SamplePosition(point, out NavMeshHit hit, searchRadius, NavMesh.AllAreas) ? hit.position : fallback;
        }
    }
}
