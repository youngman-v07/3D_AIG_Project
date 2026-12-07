using System.Collections;
using System.Collections.Generic;
using BossRaid.Common;
using UnityEngine;
using UnityEngine.Events;

namespace BossRaid.Boss
{
    // 3페이즈 발악 순환. 8방사 심판 3연속 → 탈진 빈틈 → 2페이즈 패턴 1~2개를 반복한다.
    // BossPattern이 아닌 이유: 컨트롤러가 거리로 고르는 패턴이 아니라 EmperorPhase가 3페이즈 내내 한 번 불러 끝날 때까지 도는 순환이기 때문이다.
    [RequireComponent(typeof(Health))]
    [RequireComponent(typeof(BossController))]
    public class DesperationPattern : MonoBehaviour
    {
        private const float NormalMotionSpeed = 1f;

        [SerializeField] private SectorJudgment _judgment;
        [SerializeField] private Transform _arenaCenter;

        [Header("황제의 심판")]
        [SerializeField, Min(1)] private int _sectorCount = 8;
        [SerializeField, Min(0)] private int _safeCount = 2;
        [SerializeField, Min(1)] private int _repeatCount = 3;
        [SerializeField, Min(0f)] private float _telegraphTime = 2f;
        [SerializeField] private int _damage = 40;
        [SerializeField] private float _judgmentRadius = 45f;
        [SerializeField] private bool _spears = true;
        [SerializeField] private bool _lightning = true;
        [SerializeField, Min(0f)] private float _roarTime = 1f;
        // 연속 심판 사이에 안전 구역을 읽고 옮겨 갈 틈.
        [SerializeField, Min(0f)] private float _judgmentGap = 0.4f;

        [Header("탈진 빈틈")]
        [SerializeField, Min(0f)] private float _exhaustedTime = 3.5f;

        [Header("패턴 연계")]
        [SerializeField, Min(1)] private int _chainMin = 1;
        [SerializeField, Min(1)] private int _chainMax = 2;
        [SerializeField, Min(0f)] private float _patternInterval = 1f;
        // 쓸 수 있는 패턴이 없어 연계가 끝나지 않는 경우에 순환이 멈추지 않게 하는 상한.
        [SerializeField, Min(0f)] private float _chainTimeout = 20f;

        [Header("속도 보정")]
        [SerializeField, Min(0.1f)] private float _motionSpeedScale = 1.25f;
        // 예고 시간은 2페이즈 값에 이 비율을 곱한 아래로 내려가지 않는다.
        [SerializeField, Range(0.1f, 1f)] private float _minTelegraphRatio = 0.7f;
        // 심판 예고의 기준이 되는 2페이즈 값(발코니 심판의 예고 시간).
        [SerializeField, Min(0f)] private float _p2TelegraphReference = 2f;

        // 연출은 에셋이 정해진 뒤 씬에서 연결한다. 애니메이터가 아직 없어 속도는 값만 내보낸다.
        [Header("연출 훅")]
        [SerializeField] private UnityEvent _onRoar;
        [SerializeField] private UnityEvent _onExhaustedStart;
        [SerializeField] private UnityEvent _onExhaustedEnd;
        [SerializeField] private UnityEvent<float> _onMotionSpeed;

        private readonly List<int> _lastSafe = new List<int>();
        private readonly List<int> _avoid = new List<int>();
        private Health _health;
        private BossController _controller;
        private int _chainFinished;
        private bool _cycling;
        private bool _exhausted;

        private void Awake()
        {
            _health = GetComponent<Health>();
            _controller = GetComponent<BossController>();
        }

        private void OnDisable()
        {
            _controller.OnAttackFinished -= HandleAttackFinished;
        }

        // 속도 보정으로 줄어든 예고 시간이 2페이즈 값의 최소 비율 아래로 내려가지 않게 막는다.
        public float ClampTelegraph(float time, float p2Reference)
        {
            return Mathf.Max(time, p2Reference * _minTelegraphRatio);
        }

        // 끝나지 않는 순환이다. 필수 연결이 비면 바로 끝나고, 그때는 호출한 쪽이 컨트롤러를 재개한다.
        public IEnumerator Cycle(Transform target)
        {
            if (_judgment == null || _arenaCenter == null) yield break;

            _cycling = true;
            _controller.Hold();
            while (!_controller.IsHolding) yield return null;

            _controller.SetPatternInterval(_patternInterval);
            _onMotionSpeed.Invoke(_motionSpeedScale);

            while (true)
            {
                yield return Judgments();
                yield return Exhausted();
                yield return Chain();
            }
        }

        // 플레이어 사망·보스 사망으로 Cycle이 끊겼을 때 예고, 무적, 정지를 되돌린다.
        public void Cancel()
        {
            _controller.OnAttackFinished -= HandleAttackFinished;
            if (!_cycling) return;

            _cycling = false;
            if (_judgment != null) _judgment.Cancel();
            if (_exhausted)
            {
                _exhausted = false;
                _onExhaustedEnd.Invoke();
            }
            _onMotionSpeed.Invoke(NormalMotionSpeed);
            _health.SetInvincible(false);
            // 죽었거나 게임이 끝난 컨트롤러는 Resume을 무시하므로 여기서 되살아나지 않는다.
            _controller.Resume();
        }

        private IEnumerator Judgments()
        {
            _onRoar.Invoke();
            yield return new WaitForSeconds(_roarTime);

            float telegraph = ClampTelegraph(_telegraphTime, _p2TelegraphReference);
            // 직전 순환의 마지막 안전 구역부터 이번 3연속에서 쓴 구역까지 모두 피해, 연속마다 안전 구역이 달라지게 한다.
            _avoid.Clear();
            _avoid.AddRange(_lastSafe);
            for (int i = 0; i < _repeatCount; i++)
            {
                yield return _judgment.Run(_sectorCount, _safeCount, telegraph, _damage, _arenaCenter, _judgmentRadius,
                    _spears, _lightning, null, _avoid.ToArray());

                _lastSafe.Clear();
                for (int s = 0; s < _judgment.LastSafeSectors.Count; s++) _lastSafe.Add(_judgment.LastSafeSectors[s]);
                _avoid.AddRange(_lastSafe);
                if (i < _repeatCount - 1) yield return new WaitForSeconds(_judgmentGap);
            }
        }

        // 보스는 Hold 상태라 공격하지 않고, 무적은 EmperorPhase가 전환 연출 뒤에 이미 풀었으므로 그대로 맞는다.
        private IEnumerator Exhausted()
        {
            _exhausted = true;
            _onExhaustedStart.Invoke();
            yield return new WaitForSeconds(_exhaustedTime);
            _exhausted = false;
            _onExhaustedEnd.Invoke();
        }

        // 컨트롤러가 거리에 맞춰 2페이즈 패턴을 고르게 두고, 끝난 공격 수만 센다.
        private IEnumerator Chain()
        {
            int count = Random.Range(_chainMin, Mathf.Max(_chainMin, _chainMax) + 1);
            _chainFinished = 0;
            _controller.OnAttackFinished += HandleAttackFinished;
            _controller.Resume();

            float deadline = Time.time + _chainTimeout;
            while (_chainFinished < count && Time.time < deadline) yield return null;

            _controller.OnAttackFinished -= HandleAttackFinished;
            // 진행 중인 공격과 빈틈은 끊지 않고 끝난 뒤에 멈춘다.
            _controller.Hold();
            while (!_controller.IsHolding) yield return null;
        }

        private void HandleAttackFinished()
        {
            _chainFinished++;
        }
    }
}
