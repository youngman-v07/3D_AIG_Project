using System;
using UnityEngine;
using UnityEngine.AI;

namespace BossRaid.Boss
{
    public enum KnightAction { Combo, Wave, Leap, Fall }

    // 흑기사 클립 재생. 공격 패턴이 동작과 타격 순번을 지정하고, 그 밖의 시간에는 이동 속도로 대기·걷기를 고른다.
    [RequireComponent(typeof(NavMeshAgent))]
    public class KnightMotion : MonoBehaviour
    {
        private const float MinDuration = 0.01f;

        [Serializable]
        private class Clip
        {
            [SerializeField] private string _state;
            [SerializeField] private float _length;
            // 클립 안에서 타격(발사·착지)이 일어나는 시각(초).
            [SerializeField] private float[] _hits;

            public Clip(string state, float length, params float[] hits)
            {
                _state = state;
                _length = length;
                _hits = hits;
            }

            public string State => _state;
            public float Length => _length;
            public float[] Hits => _hits;
        }

        [SerializeField] private Animator _animator;

        [Header("공격·컷신 클립")]
        [SerializeField] private Clip _combo = new Clip("Knight_Combo", 4.5f, 0.8f, 1.5f, 2.7f);
        [SerializeField] private Clip _wave = new Clip("Knight_Wave", 2.2f, 1f);
        [SerializeField] private Clip _leap = new Clip("Knight_Leap", 3.3f, 1.3f);
        [SerializeField] private Clip _fall = new Clip("Knight_Fall", 3f, 3f);

        [Header("이동")]
        [SerializeField] private string _idleState = "Knight_Idle";
        [SerializeField] private string _walkState = "Knight_Walk";
        // 걷기 클립을 만든 속도(m/s). 실제 속도에 비례해 재생해야 발이 미끄러지지 않는다.
        [SerializeField, Min(0.1f)] private float _walkClipSpeed = 3f;
        [SerializeField, Min(0f)] private float _walkThreshold = 0.2f;
        [SerializeField, Min(0f)] private float _blendTime = 0.15f;

        private NavMeshAgent _agent;
        private int _idleHash;
        private int _walkHash;
        private Clip _current;
        private int _hit;
        private bool _recovering;
        private float _recoveryLeft;
        // 0이면 이동 클립이 아닌 것을 재생 중이라, 다음 이동 판단에서 반드시 다시 섞는다.
        private int _locomotionHash;

        // 2페이즈에는 기사 몸이 꺼지므로, 그때 들어오는 호출은 조용히 넘긴다.
        private bool IsReady => _animator != null && _animator.isActiveAndEnabled;

        private void Awake()
        {
            _agent = GetComponent<NavMeshAgent>();
            _idleHash = Animator.StringToHash(_idleState);
            _walkHash = Animator.StringToHash(_walkState);
        }

        private void Update()
        {
            if (!IsReady) return;

            Vector3 velocity = _agent.velocity;
            velocity.y = 0f;
            float speed = velocity.magnitude;
            bool walking = speed > _walkThreshold;

            if (_current != null)
            {
                if (!_recovering) return;
                // 빈틈 동작이 끝나기 전에 걷기 시작하면 미끄러져 보이므로 바로 걷기로 넘어간다.
                _recoveryLeft -= Time.deltaTime;
                if (_recoveryLeft > 0f && !walking) return;
                _current = null;
            }

            int next = walking ? _walkHash : _idleHash;
            if (next != _locomotionHash)
            {
                _locomotionHash = next;
                _animator.CrossFadeInFixedTime(next, _blendTime, 0);
            }
            _animator.speed = walking ? speed / _walkClipSpeed : 1f;
        }

        // 예고 시간이 클립의 간격과 다르면 재생 속도를 맞춰, 예고가 끝나는 순간에 타격 자세가 오게 한다.
        public void Windup(KnightAction action, int hit, float duration)
        {
            if (!IsReady) return;

            _current = Find(action);
            _hit = Mathf.Clamp(hit, 0, _current.Hits.Length - 1);
            _recovering = false;
            _locomotionHash = 0;

            float start = _hit == 0 ? 0f : _current.Hits[_hit - 1];
            // 연속 타격은 같은 클립의 이어지는 구간이라 섞지 않고 그 자리부터 이어 재생한다.
            if (_hit == 0) _animator.CrossFadeInFixedTime(_current.State, _blendTime, 0, start);
            else _animator.PlayInFixedTime(_current.State, 0, start);
            _animator.speed = (_current.Hits[_hit] - start) / Mathf.Max(duration, MinDuration);
        }

        public void Strike()
        {
            if (!IsReady || _current == null) return;

            // 프레임 간격 때문에 생긴 오차를 없애, 데미지가 들어가는 프레임에 타격 자세를 보여 준다.
            _animator.PlayInFixedTime(_current.State, 0, _current.Hits[_hit]);
            _animator.speed = 1f;
            _recovering = true;
            _recoveryLeft = _current.Length - _current.Hits[_hit];
        }

        // 공격이 중간에 끊기면 바로 대기·걷기로 돌아간다.
        public void Rest()
        {
            _current = null;
            _locomotionHash = 0;
        }

        private Clip Find(KnightAction action)
        {
            switch (action)
            {
                case KnightAction.Combo: return _combo;
                case KnightAction.Wave: return _wave;
                case KnightAction.Leap: return _leap;
                default: return _fall;
            }
        }
    }
}
