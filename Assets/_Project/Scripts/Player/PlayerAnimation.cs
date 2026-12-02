using System;
using UnityEngine;
using BossRaid.Common;

namespace BossRaid.Player
{
    [RequireComponent(typeof(PlayerController), typeof(Health))]
    public class PlayerAnimation : MonoBehaviour
    {
        [Serializable]
        private class ActionClip
        {
            [SerializeField] private string _stateName;
            [SerializeField] private float _clipLength = 1f;
            // 클립 앞부분의 준비 동작이 길면 판정 시점과 어긋나서, 휘두르기 직전부터 재생한다
            [SerializeField, Range(0f, 0.9f)] private float _startNormalized;
            // 호출한 쪽이 시간을 주지 않을 때 쓰는 재생 시간
            [SerializeField] private float _defaultDuration = 0.6f;

            public ActionClip(string stateName, float clipLength, float startNormalized, float defaultDuration)
            {
                _stateName = stateName;
                _clipLength = clipLength;
                _startNormalized = startNormalized;
                _defaultDuration = defaultDuration;
            }

            public string StateName => _stateName;
            public float ClipLength => _clipLength;
            public float StartNormalized => _startNormalized;
            public float DefaultDuration => _defaultDuration;
        }

        private const string SpeedParam = "Speed";
        private const string ActionSpeedParam = "ActionSpeed";

        [SerializeField] private Animator _animator;
        [SerializeField] private float _speedDamp = 0.08f;
        [SerializeField] private float _crossFadeTime = 0.08f;

        [Header("Posture")]
        // 모델의 대기·공격 자세가 앞으로 많이 숙여져 있어서, 애니메이션이 끝난 뒤 척추를 뒤로 펴 준다. 0이면 끈다
        [SerializeField, Range(0f, 40f)] private float _uprightDegrees = 12f;
        // 돌진·베기 동작에서 몸통이 이 각도보다 더 기울면, 초과분만큼 추가로 편다 (앞뒤·좌우 각각)
        [SerializeField, Range(10f, 90f)] private float _maxLeanDegrees = 30f;
        // 한 번에 추가로 펴 주는 각도의 상한. 너무 크면 동작이 어색해진다
        [SerializeField, Range(0f, 60f)] private float _maxExtraDegrees = 40f;

        [Header("Light Combo (index = combo step)")]
        [SerializeField] private ActionClip[] _lightSlashes =
        {
            new ActionClip("Slash1", 1.00f, 0.35f, 0.7f),
            new ActionClip("Slash2", 0.93f, 0.35f, 0.7f),
            new ActionClip("Slash3", 0.97f, 0.40f, 1.0f),
        };

        [Header("Other Actions")]
        [SerializeField] private ActionClip _heavy = new ActionClip("Attack", 1.20f, 0.10f, 0.6f);
        [SerializeField] private ActionClip _roll = new ActionClip("Roll", 2.37f, 0.05f, 0.45f);
        [SerializeField] private ActionClip _hit = new ActionClip("Impact", 1.20f, 0.00f, 0.6f);
        [SerializeField] private ActionClip _drink = new ActionClip("Drink", 8.87f, 0.00f, 1.2f);
        [SerializeField] private ActionClip _death = new ActionClip("Death", 2.40f, 0.00f, 2.4f);

        private PlayerController _controller;
        private PlayerCombat _combat;
        private PlayerFlask _flask;
        private Health _health;
        private int _speedHash;
        private int _actionSpeedHash;
        private Transform[] _spineBones;
        private Transform _hipsBone;
        private Transform _headBone;

        private void Awake()
        {
            _controller = GetComponent<PlayerController>();
            _combat = GetComponent<PlayerCombat>();
            _flask = GetComponent<PlayerFlask>();
            _health = GetComponent<Health>();
            if (_animator == null) _animator = GetComponentInChildren<Animator>();

            _speedHash = Animator.StringToHash(SpeedParam);
            _actionSpeedHash = Animator.StringToHash(ActionSpeedParam);

            // 이동은 CharacterController가 맡으므로 클립에 박힌 루트 이동이 겹치면 안 된다
            _animator.applyRootMotion = false;

            CacheSpineBones();
        }

        // 척추가 없는 아바타일 수 있어서, 찾은 뼈만 모은다
        private void CacheSpineBones()
        {
            HumanBodyBones[] candidates = { HumanBodyBones.Spine, HumanBodyBones.Chest, HumanBodyBones.UpperChest };
            var found = new System.Collections.Generic.List<Transform>(candidates.Length);
            for (int i = 0; i < candidates.Length; i++)
            {
                Transform bone = _animator.GetBoneTransform(candidates[i]);
                if (bone != null) found.Add(bone);
            }
            _spineBones = found.ToArray();
            _hipsBone = _animator.GetBoneTransform(HumanBodyBones.Hips);
            _headBone = _animator.GetBoneTransform(HumanBodyBones.Head);
        }

        private void OnEnable()
        {
            if (_combat != null) _combat.OnAttackStarted += HandleAttackStarted;
            if (_flask != null) _flask.OnDrinkStarted += HandleDrinkStarted;
            _controller.OnDodgeStarted += HandleDodgeStarted;
            _health.OnDamaged += HandleDamaged;
            _health.OnDeath += HandleDeath;
        }

        private void OnDisable()
        {
            if (_combat != null) _combat.OnAttackStarted -= HandleAttackStarted;
            if (_flask != null) _flask.OnDrinkStarted -= HandleDrinkStarted;
            _controller.OnDodgeStarted -= HandleDodgeStarted;
            _health.OnDamaged -= HandleDamaged;
            _health.OnDeath -= HandleDeath;
        }

        private void Update()
        {
            if (_health.IsDead) return;

            float normalizedSpeed = _controller.PlanarVelocity.magnitude / _controller.MoveSpeed;
            _animator.SetFloat(_speedHash, normalizedSpeed, _speedDamp, Time.deltaTime);
        }

        // 애니메이터가 포즈를 쓴 다음에 보정해야 덮어써지지 않는다
        private void LateUpdate()
        {
            // 사망 모션은 바닥에 쓰러지는 자세라서 펴면 어색해진다
            bool hasBones = _spineBones.Length > 0 && _hipsBone != null && _headBone != null;
            if (!hasBones || _health.IsDead) return;
            if (_uprightDegrees <= 0f && _maxExtraDegrees <= 0f) return;

            Vector3 rightAxis = _animator.transform.right;
            Vector3 forwardAxis = _animator.transform.forward;

            // 엉덩이에서 머리까지의 선이 수직에서 얼마나 기울었는지로 몸통 기울기를 잰다
            Vector3 spine = _headBone.position - _hipsBone.position;
            float pitch = Vector3.SignedAngle(Vector3.up, Vector3.ProjectOnPlane(spine, rightAxis), rightAxis);
            float roll = Vector3.SignedAngle(Vector3.up, Vector3.ProjectOnPlane(spine, forwardAxis), forwardAxis);

            float pitchCorrection = _uprightDegrees + ExcessBeyondLimit(pitch - _uprightDegrees);
            float rollCorrection = ExcessBeyondLimit(roll);

            float count = _spineBones.Length;
            Quaternion perBone = Quaternion.AngleAxis(-pitchCorrection / count, rightAxis)
                               * Quaternion.AngleAxis(-rollCorrection / count, forwardAxis);
            for (int i = 0; i < _spineBones.Length; i++)
            {
                _spineBones[i].rotation = perBone * _spineBones[i].rotation;
            }
        }

        // 한계선을 넘은 만큼만, 부호를 유지한 채 상한까지 돌려준다
        private float ExcessBeyondLimit(float angle)
        {
            float excess = Mathf.Max(0f, Mathf.Abs(angle) - _maxLeanDegrees);
            return Mathf.Sign(angle) * Mathf.Min(excess, _maxExtraDegrees);
        }

        private void HandleAttackStarted(PlayerCombat.AttackData data, int slashIndex)
        {
            ActionClip clip = slashIndex >= 0 && slashIndex < _lightSlashes.Length ? _lightSlashes[slashIndex] : _heavy;
            Play(clip, data.windup + data.active + data.recovery);
        }

        private void HandleDodgeStarted(float duration)
        {
            Play(_roll, duration);
        }

        private void HandleDrinkStarted(float duration)
        {
            Play(_drink, duration);
        }

        private void HandleDamaged(int amount, Vector3 hitPoint)
        {
            if (_health.IsDead) return;
            Play(_hit, 0f);
        }

        private void HandleDeath()
        {
            Play(_death, 0f);
        }

        // 코드가 정한 지속 시간에 클립 남은 구간이 맞도록 재생 속도를 정한다
        private void Play(ActionClip clip, float duration)
        {
            if (duration <= 0f) duration = clip.DefaultDuration;

            float remaining = clip.ClipLength * (1f - clip.StartNormalized);
            _animator.SetFloat(_actionSpeedHash, remaining / duration);
            _animator.CrossFadeInFixedTime(clip.StateName, _crossFadeTime, 0, clip.StartNormalized * clip.ClipLength);
        }
    }
}
