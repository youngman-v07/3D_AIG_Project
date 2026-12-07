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

        [Header("Locomotion Posture")]
        // 대기·걷기·달리기 클립 자체가 앞으로 14~30° 숙여져 있고 옆으로도 기울어 있어서, 이동 중에만 목표 각도까지 더 편다
        [SerializeField] private string _locomotionStateName = "Locomotion";
        [SerializeField, Range(-10f, 30f)] private float _locomotionTargetPitch = 6f;
        [SerializeField, Range(0f, 45f)] private float _locomotionMaxPitchCorrection = 30f;
        [SerializeField, Range(0f, 45f)] private float _locomotionMaxRollCorrection = 20f;
        // 공격·구르기와 오갈 때 몸통이 튀지 않도록 보정 비중을 초당 이만큼씩만 바꾼다
        [SerializeField, Range(1f, 30f)] private float _postureBlendSpeed = 12f;
        [SerializeField, Range(1, 4)] private int _locomotionPasses = 3;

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
        private int _locomotionHash;
        private float _locomotionWeight;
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
            _locomotionHash = Animator.StringToHash(_locomotionStateName);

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

            // 전환 중에는 이전·다음 동작이 섞여 있어서, 이동 상태가 온전할 때만 보정한다
            bool inLocomotion = !_animator.IsInTransition(0)
                && _animator.GetCurrentAnimatorStateInfo(0).shortNameHash == _locomotionHash;
            _locomotionWeight = Mathf.MoveTowards(_locomotionWeight, inLocomotion ? 1f : 0f, _postureBlendSpeed * Time.deltaTime);

            if (_uprightDegrees <= 0f && _maxExtraDegrees <= 0f && _locomotionWeight <= 0f) return;

            MeasureLean(out float pitch, out float roll);
            float pitchCorrection = _uprightDegrees + ExcessBeyondLimit(pitch - _uprightDegrees);
            float rollCorrection = ExcessBeyondLimit(roll);
            ApplySpineCorrection(pitchCorrection, rollCorrection);

            // 척추를 돌려도 엉덩이~머리 선은 돌린 각도의 일부만 따라오므로, 남은 기울기를 다시 재서 목표에 가까워질 때까지 되풀이한다
            for (int pass = 0; pass < _locomotionPasses && _locomotionWeight > 0f; pass++)
            {
                MeasureLean(out pitch, out roll);
                float pitchExtra = _locomotionWeight * Mathf.Clamp(pitch - _locomotionTargetPitch, 0f, _locomotionMaxPitchCorrection);
                float rollExtra = _locomotionWeight * Mathf.Clamp(roll, -_locomotionMaxRollCorrection, _locomotionMaxRollCorrection);
                ApplySpineCorrection(pitchExtra, rollExtra);
            }
        }

        // 엉덩이에서 머리까지의 선이 수직에서 얼마나 기울었는지로 몸통 기울기를 잰다
        private void MeasureLean(out float pitch, out float roll)
        {
            Vector3 rightAxis = _animator.transform.right;
            Vector3 forwardAxis = _animator.transform.forward;
            Vector3 spine = _headBone.position - _hipsBone.position;
            pitch = Vector3.SignedAngle(Vector3.up, Vector3.ProjectOnPlane(spine, rightAxis), rightAxis);
            roll = Vector3.SignedAngle(Vector3.up, Vector3.ProjectOnPlane(spine, forwardAxis), forwardAxis);
        }

        private void ApplySpineCorrection(float pitchCorrection, float rollCorrection)
        {
            float count = _spineBones.Length;
            Quaternion perBone = Quaternion.AngleAxis(-pitchCorrection / count, _animator.transform.right)
                               * Quaternion.AngleAxis(-rollCorrection / count, _animator.transform.forward);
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
