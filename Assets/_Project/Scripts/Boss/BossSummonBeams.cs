using System.Collections.Generic;
using BossRaid.Common;
using UnityEngine;

namespace BossRaid.Boss
{
    // 소환 중 보스 코어와 각 미니언을 빛줄기로 잇는다. 미니언이 보스를 지키고 있다는 걸 보여 줘서
    // "미니언을 잡아야 무적이 풀린다"는 규칙을 설명 없이 읽히게 한다.
    [RequireComponent(typeof(BossPhase))]
    public class BossSummonBeams : MonoBehaviour
    {
        private const float TwoPi = Mathf.PI * 2f;

        // 비활성 상태로 둔 LineRenderer. 미니언마다 복제해서 쓴다. 한 판에 한 번만 소환하므로 풀링하지 않는다.
        [SerializeField] private LineRenderer _beamTemplate;
        [SerializeField] private Transform _origin;
        // 미니언 피벗은 발밑이라 몸통 높이로 올려서 잇는다.
        [SerializeField] private float _minionHeight = 0.7f;
        [SerializeField] private float _width = 0.12f;
        [SerializeField, Range(0f, 1f)] private float _pulseAmount = 0.35f;
        // 초당 맥동 횟수.
        [SerializeField] private float _pulseRate = 1.5f;
        // 미니언이 죽으면 줄이 이 시간 동안 가늘어지며 사라진다.
        [SerializeField] private float _breakTime = 0.25f;

        private sealed class Beam
        {
            public LineRenderer Line { get; set; }
            public Transform Minion { get; set; }
            public Health Health { get; set; }
            public float BreakElapsed { get; set; }
        }

        private readonly List<Beam> _beams = new List<Beam>();
        private BossPhase _phase;

        private void Awake()
        {
            _phase = GetComponent<BossPhase>();
            _beamTemplate.gameObject.SetActive(false);
        }

        private void OnEnable()
        {
            _phase.OnMinionSpawned += HandleMinionSpawned;
            _phase.OnShieldEnded += HandleShieldEnded;
        }

        private void OnDisable()
        {
            _phase.OnMinionSpawned -= HandleMinionSpawned;
            _phase.OnShieldEnded -= HandleShieldEnded;
        }

        private void HandleMinionSpawned(MinionController minion)
        {
            LineRenderer line = Instantiate(_beamTemplate, transform);
            line.positionCount = 2;
            line.useWorldSpace = true;
            line.gameObject.SetActive(true);
            _beams.Add(new Beam { Line = line, Minion = minion.transform, Health = minion.GetComponent<Health>() });
        }

        private void HandleShieldEnded()
        {
            for (int i = 0; i < _beams.Count; i++) Destroy(_beams[i].Line.gameObject);
            _beams.Clear();
        }

        private void LateUpdate()
        {
            if (_beams.Count == 0) return;

            float pulse = 1f + _pulseAmount * Mathf.Sin(Time.time * _pulseRate * TwoPi);
            for (int i = _beams.Count - 1; i >= 0; i--)
            {
                Beam beam = _beams[i];
                // 미니언은 죽은 뒤 가라앉는 동안에도 남아 있으므로, 사망 순간부터 줄을 끊는다.
                float life = 1f;
                if (beam.Health.IsDead)
                {
                    beam.BreakElapsed += Time.deltaTime;
                    life = 1f - Mathf.Clamp01(beam.BreakElapsed / _breakTime);
                    if (life <= 0f)
                    {
                        Destroy(beam.Line.gameObject);
                        _beams.RemoveAt(i);
                        continue;
                    }
                }

                beam.Line.SetPosition(0, _origin.position);
                beam.Line.SetPosition(1, beam.Minion.position + Vector3.up * _minionHeight);
                beam.Line.widthMultiplier = _width * pulse * life;
            }
        }
    }
}
