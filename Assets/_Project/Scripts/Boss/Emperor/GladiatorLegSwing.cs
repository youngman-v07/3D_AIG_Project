using UnityEngine;

namespace BossRaid.Boss
{
    // 돌진·런지는 NavMeshAgent.Move로 밀어서 agent.velocity가 0으로 남으므로, 실제 위치 변화로 걸음을 판단한다.
    public class GladiatorLegSwing : MonoBehaviour
    {
        private const float TwoPi = Mathf.PI * 2f;

        [SerializeField] private Transform _legL;
        [SerializeField] private Transform _legR;
        // 걸은 거리에 맞춰 위상을 넘겨야 발이 바닥에서 미끄러져 보이지 않는다.
        [SerializeField, Min(0.01f)] private float _strideLength = 0.6f;
        [SerializeField, Range(0f, 90f)] private float _maxAngle = 25f;
        // 이보다 느리면 멈춘 것으로 보고 다리를 모은다. 회전만 할 때 다리가 떨리지 않게 한다.
        [SerializeField, Min(0f)] private float _moveSpeedThreshold = 0.2f;
        [SerializeField, Min(0f)] private float _blendSpeed = 4f;
        // 소환·Warp로 한 프레임에 크게 옮겨지면 걸음이 아니므로 무시한다.
        [SerializeField, Min(0f)] private float _maxStepPerFrame = 1f;

        private Quaternion _restL;
        private Quaternion _restR;
        private Vector3 _lastPosition;
        private float _phase;
        private float _blend;

        private void Awake()
        {
            _restL = _legL.localRotation;
            _restR = _legR.localRotation;
        }

        // 풀에서 다시 꺼내질 때 이전 위치와 비교하면 순간이동을 걸음으로 읽는다.
        private void OnEnable()
        {
            _lastPosition = transform.position;
            _phase = 0f;
            _blend = 0f;
            Apply(0f);
        }

        // 에이전트 이동이 끝난 뒤의 위치를 읽어야 같은 프레임의 이동이 빠지지 않는다.
        private void LateUpdate()
        {
            Vector3 position = transform.position;
            Vector3 delta = position - _lastPosition;
            _lastPosition = position;
            delta.y = 0f;

            float distance = delta.magnitude;
            if (distance > _maxStepPerFrame) distance = 0f;

            float deltaTime = Time.deltaTime;
            bool moving = deltaTime > 0f && distance / deltaTime > _moveSpeedThreshold;
            _blend = Mathf.MoveTowards(_blend, moving ? 1f : 0f, _blendSpeed * deltaTime);
            _phase = Mathf.Repeat(_phase + distance / _strideLength * TwoPi, TwoPi);

            Apply(Mathf.Sin(_phase) * _maxAngle * _blend);
        }

        private void Apply(float angle)
        {
            _legL.localRotation = _restL * Quaternion.AngleAxis(angle, Vector3.right);
            _legR.localRotation = _restR * Quaternion.AngleAxis(-angle, Vector3.right);
        }
    }
}
