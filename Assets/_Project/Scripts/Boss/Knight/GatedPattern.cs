using UnityEngine;

namespace BossRaid.Boss
{
    // 흑기사 보스전의 패턴 공통 부분: 예고 잠금, 대상 레이어, 중간에 끊겼을 때의 정리.
    public abstract class GatedPattern : BossPattern
    {
        private const float MinFacingSqrDistance = 0.0001f;

        [SerializeField] private TelegraphGate _gate;
        [SerializeField] private LayerMask _targetMask;

        protected TelegraphGate Gate => _gate;
        protected LayerMask TargetMask => _targetMask;

        // 본체는 NavMeshAgent의 baseOffset만큼 떠 있을 수 있어, 바닥 기준 위치가 필요할 때 쓴다.
        protected Vector3 GroundPosition => new Vector3(transform.position.x, 0f, transform.position.z);

        public override void Cancel()
        {
            Cleanup();
            _gate.Release(this);
        }

        // 예고·투사체·자세처럼 공격이 끊기면 남는 것을 치운다.
        protected virtual void Cleanup() { }

        // 보스의 피벗 높이와 대상의 높이가 달라 수평 방향만 본다.
        protected void FaceFlat(Vector3 point)
        {
            Vector3 direction = point - transform.position;
            direction.y = 0f;
            if (direction.sqrMagnitude < MinFacingSqrDistance) return;

            transform.rotation = Quaternion.LookRotation(direction);
        }
    }
}
