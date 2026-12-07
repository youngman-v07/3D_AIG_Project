using System;
using UnityEngine;
using UnityEngine.AI;

namespace BossRaid.Boss
{
    public enum WolfAction { Slash, ChargeWindup, ChargeTurn, Gallop, Skid, Sink, Emerge, Leap, Howl, TakeSword, Stagger }

    // 늑대 클립 재생. 검은 늑대·하얀 늑대·분신이 함께 쓰므로 클립 목록은 인스펙터에서 정한다.
    public class WolfMotion : MonoBehaviour
    {
        private const float MinDuration = 0.01f;

        [Serializable]
        private class Clip
        {
            [SerializeField] private WolfAction _action;
            [SerializeField] private string _state;
            [SerializeField] private float _length;
            // 클립 안에서 타격(발사·착지)이 일어나는 시각(초).
            [SerializeField] private float[] _hits;

            public WolfAction Action => _action;
            public string State => _state;
            public float Length => _length;
            public float[] Hits => _hits;
        }

        [SerializeField] private Animator _animator;
        [SerializeField] private Clip[] _clips;

        [Header("이동")]
        [SerializeField] private string _idleState;
        [SerializeField] private string _runState;
        // 달리기 클립을 만든 속도(m/s). 실제 속도에 비례해 재생해야 발이 미끄러지지 않는다.
        [SerializeField, Min(0.1f)] private float _runClipSpeed = 6f;
        [SerializeField, Min(0f)] private float _runThreshold = 0.2f;
        [SerializeField, Min(0f)] private float _blendTime = 0.15f;

        private NavMeshAgent _agent;
        private int _idleHash;
        private int _runHash;
        private Clip _current;
        private int _hit;
        private float _playhead;
        private bool _recovering;
        private float _recoveryLeft;
        // 0이면 이동 클립이 아닌 것을 재생 중이라, 다음 이동 판단에서 반드시 다시 섞는다.
        private int _locomotionHash;

        // 늑대 몸이 꺼져 있을 때 들어오는 호출은 조용히 넘긴다.
        private bool IsReady => _animator != null && _animator.isActiveAndEnabled;

        private void Awake()
        {
            // 분신은 에이전트 없이 옮겨지므로 없어도 된다.
            _agent = GetComponent<NavMeshAgent>();
            _idleHash = Animator.StringToHash(_idleState);
            _runHash = Animator.StringToHash(_runState);
        }

        private void OnDisable()
        {
            // 꺼졌다 다시 켜지면 Animator가 처음 상태로 돌아가므로 기억도 버린다.
            Rest();
        }

        private void Update()
        {
            if (!IsReady) return;

            float speed = FlatSpeed();
            bool running = speed > _runThreshold;

            if (_current != null)
            {
                _playhead += Time.deltaTime * _animator.speed;
                if (!_recovering) return;
                // 빈틈 동작이 끝나기 전에 달리기 시작하면 미끄러져 보이므로 바로 달리기로 넘어간다.
                _recoveryLeft -= Time.deltaTime;
                if (_recoveryLeft > 0f && !running) return;
                _current = null;
            }

            int next = running ? _runHash : _idleHash;
            if (next != _locomotionHash)
            {
                _locomotionHash = next;
                _animator.CrossFadeInFixedTime(next, _blendTime, 0);
            }
            _animator.speed = running ? speed / _runClipSpeed : 1f;
        }

        // 예고 시간이 클립의 간격과 다르면 재생 속도를 맞춰, 예고가 끝나는 순간에 타격 자세가 오게 한다.
        public void Windup(WolfAction action, int hit, float duration)
        {
            Clip clip = IsReady ? Find(action) : null;
            if (clip == null) return;

            int index = Mathf.Clamp(hit, 0, clip.Hits.Length - 1);
            float previousHit = index == 0 ? 0f : clip.Hits[index - 1];
            // 연속 타격은 이미 앞 타격을 지났으면 그 자리부터 이어야 자세가 뒤로 튀지 않는다.
            bool resume = index > 0 && _current == clip && _playhead >= previousHit && _playhead < clip.Hits[index];

            Begin(clip, resume ? _playhead : previousHit);
            _hit = index;
            if (index == 0) _animator.CrossFadeInFixedTime(clip.State, _blendTime, 0, 0f);
            else if (!resume) _animator.PlayInFixedTime(clip.State, 0, previousHit);
            _animator.speed = (clip.Hits[index] - _playhead) / Mathf.Max(duration, MinDuration);
        }

        public void Strike()
        {
            if (!IsReady || _current == null || _current.Hits.Length == 0) return;

            // 프레임 간격 때문에 생긴 오차를 없애, 데미지가 들어가는 프레임에 타격 자세를 보여 준다.
            _playhead = _current.Hits[_hit];
            _animator.PlayInFixedTime(_current.State, 0, _playhead);
            _animator.speed = 1f;
            Recover(_current.Length - _playhead);
        }

        // 클립을 처음부터 보여 주고 끝나면 대기·달리기로 돌아간다.
        public void Follow(WolfAction action)
        {
            Clip clip = IsReady ? Find(action) : null;
            if (clip == null) return;

            Play(clip);
            Recover(clip.Length);
        }

        // 돌진·기절처럼 길이가 상황에 따라 다른 동작은 다음 지시가 올 때까지 붙잡는다.
        public void Loop(WolfAction action)
        {
            Clip clip = IsReady ? Find(action) : null;
            if (clip == null) return;

            Play(clip);
        }

        // 공격이 중간에 끊기면 바로 대기·달리기로 돌아간다.
        public void Rest()
        {
            _current = null;
            _locomotionHash = 0;
        }

        private void Play(Clip clip)
        {
            Begin(clip, 0f);
            _animator.CrossFadeInFixedTime(clip.State, _blendTime, 0, 0f);
            _animator.speed = 1f;
        }

        private void Begin(Clip clip, float playhead)
        {
            _current = clip;
            _hit = 0;
            _playhead = playhead;
            _recovering = false;
            _locomotionHash = 0;
        }

        private void Recover(float duration)
        {
            _recovering = true;
            _recoveryLeft = duration;
        }

        private float FlatSpeed()
        {
            if (_agent == null || !_agent.isActiveAndEnabled) return 0f;

            Vector3 velocity = _agent.velocity;
            velocity.y = 0f;
            return velocity.magnitude;
        }

        private Clip Find(WolfAction action)
        {
            foreach (Clip clip in _clips)
            {
                if (clip.Action == action) return clip;
            }
            return null;
        }
    }
}
