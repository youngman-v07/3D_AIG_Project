using System;
using BossRaid.Common;
using UnityEngine;
using UnityEngine.AI;

namespace BossRaid.Boss
{
    // 골렘 모델의 피벗을 코드로 돌려 대기(숨쉬기)·걷기·공격·피격 모션을 만든다.
    // 공격 모션은 패턴이 Play로 시작하고, 끝나면 이동 상태(대기·걷기)로 자연스럽게 돌아온다.
    [RequireComponent(typeof(NavMeshAgent))]
    [RequireComponent(typeof(Health))]
    public class BossMotion : MonoBehaviour
    {
        private static readonly int ChannelCount = Enum.GetValues(typeof(MotionChannel)).Length;
        // 늦게 따라오는 단계별 채널 범위: 1 어깨, 2 팔꿈치, 3 손목.
        private const int WristLevel = 3;
        private static readonly int[] OverlapFirst = { (int)MotionChannel.ArmLX, (int)MotionChannel.ElbowLX, (int)MotionChannel.WristLX };
        private static readonly int[] OverlapLast = { (int)MotionChannel.ArmRZ, (int)MotionChannel.ElbowRZ, (int)MotionChannel.WristRZ };

        [SerializeField] private BossMotionData _data;
        // 피벗 이름으로 찾아 쓰므로, 모델이 바뀌어도 같은 이름의 피벗만 있으면 그대로 동작한다.
        [SerializeField] private Transform _modelRoot;
        // 떨림이 매 프레임 무작위로 튀면 지직거려 보여서, 펄린 노이즈를 이 속도로 훑어 부드럽게 흔든다.
        [SerializeField] private float _trembleFrequency = 25f;

        private NavMeshAgent _agent;
        private Health _health;

        private Transform _model, _torso, _breath;
        private Transform _armL, _armR, _elbowL, _elbowR, _wristL, _wristR;
        private Transform _hipL, _hipR, _kneeL, _kneeR, _hockL, _hockR;
        private Transform _shoulderL, _shoulderR;
        private Transform[] _rotated;
        private Quaternion[] _restRotations;
        private Vector3 _modelRest, _breathRest, _breathScaleRest;
        private Quaternion _modelRestRotation;
        private float _shoulderLRestY, _shoulderRRestY;

        private float[] _pose, _target, _clipPose, _flinchPose, _blendFrom, _overlapPose;
        private MotionClip _clip;
        private float _clipTime;
        private float _clipTelegraph;
        private float _flinchTime = float.MaxValue;
        private float _blendTime = float.MaxValue;
        private float _walkTime;
        private float _walkWeight;
        private float _trembleAmplitude;
        // 사망 후에는 패턴 취소 등이 Play/Stop을 불러도 쓰러지는 모션이 끊기지 않게 막는다.
        private bool _dead;

        private void Awake()
        {
            _agent = GetComponent<NavMeshAgent>();
            _health = GetComponent<Health>();

            _model = FindDeep(_modelRoot, "Model");
            _torso = FindDeep(_modelRoot, "TorsoPivot");
            _breath = FindDeep(_modelRoot, "BreathPivot");
            _armL = FindDeep(_modelRoot, "ArmPivot_L");
            _armR = FindDeep(_modelRoot, "ArmPivot_R");
            _elbowL = FindDeep(_modelRoot, "ElbowPivot_L");
            _elbowR = FindDeep(_modelRoot, "ElbowPivot_R");
            _wristL = FindDeep(_modelRoot, "WristPivot_L");
            _wristR = FindDeep(_modelRoot, "WristPivot_R");
            _hipL = FindDeep(_modelRoot, "HipPivot_L");
            _hipR = FindDeep(_modelRoot, "HipPivot_R");
            _kneeL = FindDeep(_modelRoot, "KneePivot_L");
            _kneeR = FindDeep(_modelRoot, "KneePivot_R");
            _hockL = FindDeep(_modelRoot, "HockPivot_L");
            _hockR = FindDeep(_modelRoot, "HockPivot_R");
            _shoulderL = FindDeep(_modelRoot, "Shoulder_L");
            _shoulderR = FindDeep(_modelRoot, "Shoulder_R");

            _rotated = new[] { _torso, _armL, _armR, _elbowL, _elbowR, _wristL, _wristR, _hipL, _hipR, _kneeL, _kneeR, _hockL, _hockR };
            _restRotations = new Quaternion[_rotated.Length];
            for (int i = 0; i < _rotated.Length; i++) _restRotations[i] = _rotated[i].localRotation;
            _modelRest = _model.localPosition;
            _modelRestRotation = _model.localRotation;
            _breathRest = _breath.localPosition;
            _breathScaleRest = _breath.localScale;
            _shoulderLRestY = _shoulderL.localPosition.y;
            _shoulderRRestY = _shoulderR.localPosition.y;

            _pose = new float[ChannelCount];
            _target = new float[ChannelCount];
            _clipPose = new float[ChannelCount];
            _flinchPose = new float[ChannelCount];
            _blendFrom = new float[ChannelCount];
            _overlapPose = new float[ChannelCount];
        }

        private void OnEnable()
        {
            _health.OnDamaged += HandleDamaged;
            _health.OnDeath += HandleDeath;
        }

        private void OnDisable()
        {
            _health.OnDamaged -= HandleDamaged;
            _health.OnDeath -= HandleDeath;
        }

        // telegraphTime: 패턴의 실제 예고 시간. 시트 값과 다르면 예고 구간만 늘리거나 줄여 타격 순간을 맞춘다.
        public void Play(MotionClipId id, float telegraphTime)
        {
            if (_dead) return;
            _clip = _data.GetClip(id);
            _clipTime = 0f;
            _clipTelegraph = telegraphTime > 0f ? telegraphTime : _clip.TelegraphEnd;
            StartBlend();
        }

        // 소환 직전 기를 모을 때처럼 몸 전체를 떨게 한다. 0이면 멈춘다. 단위는 m.
        public void SetTremble(float amplitude)
        {
            _trembleAmplitude = amplitude;
        }

        public void Stop()
        {
            if (_dead || _clip == null) return;
            _clip = null;
            StartBlend();
        }

        private void HandleDamaged(int amount, Vector3 hitPoint)
        {
            _flinchTime = 0f;
        }

        private void HandleDeath()
        {
            Play(MotionClipId.Death, 0f);
            _dead = true;
            _trembleAmplitude = 0f;
            // 마지막 한 방의 움찔이 쓰러지는 모션 위에 더해지면 첫 순간이 튀어서 지운다.
            _flinchTime = float.MaxValue;
        }

        private void LateUpdate()
        {
            float dt = Time.deltaTime;
            float speed = _agent.velocity.magnitude;

            if (_clip != null)
            {
                _clipTime += dt;
                float clipTime = ToClipTime(_clipTime);
                // 늦게 따라오는 손목까지 끝 자세에 닿은 뒤에 클립을 끝내야 마지막 순간 손목이 튀지 않는다.
                float settleTime = _clip.Duration + WristLevel * _data.OverlapDelay;
                if (clipTime >= settleTime && !_clip.HoldLastPose)
                {
                    _clip = null;
                    StartBlend();
                }
                else
                {
                    SampleOverlapped(_clip, clipTime, _target);
                }
            }

            // 공격 중에는 걷기 비중을 0으로 내려, 공격이 끝나면 대기부터 자연스럽게 걷기로 넘어가게 한다.
            float walkGoal = _clip == null ? Mathf.Clamp01(speed / _data.FullWalkSpeed) : 0f;
            _walkWeight = Mathf.MoveTowards(_walkWeight, walkGoal, dt / _data.BlendTime);
            _walkTime += speed * dt / _data.StrideLength * _data.WalkCycle;

            if (_clip == null) SampleWalk(_walkTime, _walkWeight, _target);

            _blendTime += dt;
            float blend = _data.BlendTime > 0f ? Mathf.Clamp01(_blendTime / _data.BlendTime) : 1f;
            for (int c = 0; c < ChannelCount; c++) _pose[c] = Mathf.Lerp(_blendFrom[c], _target[c], blend);

            MotionClip flinch = _data.GetClip(MotionClipId.Flinch);
            if (_flinchTime < flinch.Duration)
            {
                _flinchTime += dt;
                flinch.Sample(_flinchTime, _flinchPose);
                for (int c = 0; c < ChannelCount; c++) _pose[c] += _flinchPose[c];
            }

            float breathAmount = _clip == null ? 1f - _walkWeight : 0f;
            ApplyPose(breathAmount);
        }

        // 몸통·다리는 제때, 어깨·팔꿈치·손목은 한 단계씩 늦은 시각의 값을 써서 동작이 몸에서 손끝으로 흘러가게 한다.
        private void SampleOverlapped(MotionClip clip, float clipTime, float[] result)
        {
            clip.Sample(clipTime, result);
            for (int level = 1; level <= WristLevel; level++)
            {
                clip.Sample(clipTime - level * _data.OverlapDelay, _overlapPose);
                int first = OverlapFirst[level - 1], last = OverlapLast[level - 1];
                for (int c = first; c <= last; c++) result[c] = _overlapPose[c];
            }
        }

        private float ToClipTime(float realTime)
        {
            float teleEnd = _clip.TelegraphEnd;
            if (realTime < _clipTelegraph) return realTime * teleEnd / _clipTelegraph;
            return teleEnd + (realTime - _clipTelegraph);
        }

        private void StartBlend()
        {
            Array.Copy(_pose, _blendFrom, ChannelCount);
            _blendTime = 0f;
        }

        private void SampleWalk(float time, float weight, float[] result)
        {
            Array.Clear(result, 0, ChannelCount);
            if (weight <= 0f) return;

            float cycle = _data.WalkCycle;
            float p = Mathf.Repeat(time, cycle) / cycle;

            // 오른팔+왼다리, 왼팔+오른다리가 짝을 지어 번갈아 딛는다.
            SampleArm(p, out result[(int)MotionChannel.ArmRX], out result[(int)MotionChannel.ElbowRX], out result[(int)MotionChannel.WristRX]);
            SampleArm(p + 0.5f, out result[(int)MotionChannel.ArmLX], out result[(int)MotionChannel.ElbowLX], out result[(int)MotionChannel.WristLX]);
            SampleLeg(p, out result[(int)MotionChannel.HipLX], out result[(int)MotionChannel.KneeLX], out result[(int)MotionChannel.HockLX]);
            SampleLeg(p + 0.5f, out result[(int)MotionChannel.HipRX], out result[(int)MotionChannel.KneeRX], out result[(int)MotionChannel.HockRX]);

            float sinceStep = Mathf.Repeat(p, 0.5f) * cycle;
            float dip = Settle(sinceStep, _data.DipDown, _data.DipUp);
            result[(int)MotionChannel.ModelY] = -_data.RestDrop - _data.DipDepth * dip;
            result[(int)MotionChannel.TorsoX] = _data.Lean + _data.LeanNod * dip;
            result[(int)MotionChannel.TorsoY] = _data.Sway * Mathf.Sin(2f * Mathf.PI * (p - _data.SwayLag));
            result[(int)MotionChannel.TorsoZ] = -_data.Roll * Mathf.Cos(2f * Mathf.PI * (p - _data.RollLag));

            for (int c = 0; c < ChannelCount; c++) result[c] *= weight;
        }

        private void SampleArm(float phase, out float shoulder, out float elbow, out float wrist)
        {
            LimbPhase(phase, out float swing, out float lift, out float sincePlant);
            shoulder = Mathf.Lerp(_data.ArmSwing.x, _data.ArmSwing.y, swing);
            elbow = -_data.ElbowLift * lift;
            wrist = -_data.WristLift * lift + _data.WristCushion * Settle(sincePlant, _data.CushionDown, _data.CushionUp);
        }

        private void SampleLeg(float phase, out float hip, out float knee, out float hock)
        {
            LimbPhase(phase, out float swing, out float lift, out _);
            hip = Mathf.Lerp(_data.LegSwing.x, _data.LegSwing.y, swing);
            knee = _data.KneeLift * lift;
            hock = -_data.HockLift * lift;
        }

        // 주기의 Stance 비율 동안은 바닥을 짚고 뒤로 밀고, 나머지 동안 들어 올려 앞으로 옮긴다.
        private void LimbPhase(float phase, out float swing, out float lift, out float sincePlant)
        {
            phase = Mathf.Repeat(phase, 1f);
            float stance = _data.Stance;
            if (phase < stance)
            {
                swing = phase / stance;
                lift = 0f;
                sincePlant = phase * _data.WalkCycle;
                return;
            }
            float u = (phase - stance) / (1f - stance);
            swing = 1f - Ease(u);
            lift = Mathf.Sin(Mathf.PI * u);
            sincePlant = -1f;
        }

        // 0에서 down초 동안 1로 올라갔다가 up초 동안 0으로 내려오는 곡선. 시작과 끝이 이어져 튀지 않는다.
        private static float Settle(float t, float down, float up)
        {
            if (t < 0f || t > down + up) return 0f;
            return t < down ? Ease(t / down) : 1f - Ease((t - down) / up);
        }

        private static float Ease(float u)
        {
            return u * u * (3f - 2f * u);
        }

        private void ApplyPose(float breathAmount)
        {
            SetRotation(0, _pose[(int)MotionChannel.TorsoX], _pose[(int)MotionChannel.TorsoY], _pose[(int)MotionChannel.TorsoZ]);
            SetRotation(1, _pose[(int)MotionChannel.ArmLX], 0f, _pose[(int)MotionChannel.ArmLZ]);
            SetRotation(2, _pose[(int)MotionChannel.ArmRX], 0f, _pose[(int)MotionChannel.ArmRZ]);
            SetRotation(3, _pose[(int)MotionChannel.ElbowLX], 0f, _pose[(int)MotionChannel.ElbowLZ]);
            SetRotation(4, _pose[(int)MotionChannel.ElbowRX], 0f, _pose[(int)MotionChannel.ElbowRZ]);
            SetRotation(5, _pose[(int)MotionChannel.WristLX], _pose[(int)MotionChannel.WristLY], _pose[(int)MotionChannel.WristLZ]);
            SetRotation(6, _pose[(int)MotionChannel.WristRX], _pose[(int)MotionChannel.WristRY], _pose[(int)MotionChannel.WristRZ]);
            SetRotation(7, _pose[(int)MotionChannel.HipLX], 0f, 0f);
            SetRotation(8, _pose[(int)MotionChannel.HipRX], 0f, 0f);
            SetRotation(9, _pose[(int)MotionChannel.KneeLX], 0f, 0f);
            SetRotation(10, _pose[(int)MotionChannel.KneeRX], 0f, 0f);
            SetRotation(11, _pose[(int)MotionChannel.HockLX], 0f, 0f);
            SetRotation(12, _pose[(int)MotionChannel.HockRX], 0f, 0f);

            _model.localPosition = _modelRest + Vector3.up * _pose[(int)MotionChannel.ModelY] + TrembleOffset();
            // 쓰러질 때 몸 전체가 앞으로 엎어지도록 모델 루트를 기울인다. 다른 피벗과 같은 X 회전 규칙을 따른다.
            _model.localRotation = _modelRestRotation * Quaternion.AngleAxis(_pose[(int)MotionChannel.ModelPitch], Vector3.right);

            // 숨쉬기는 몸통 덩어리와 어깨만 움직여 손발이 바닥에서 떨어지지 않게 한다.
            float breath = breathAmount * Mathf.Sin(2f * Mathf.PI * Time.time / _data.BreathPeriod);
            _breath.localPosition = _breathRest + Vector3.up * (_data.BreathLift * breath);
            float swell = 1f + _data.BreathScale * breath;
            _breath.localScale = new Vector3(_breathScaleRest.x * swell, _breathScaleRest.y, _breathScaleRest.z * swell);
            SetLocalY(_shoulderL, _shoulderLRestY + _data.ShoulderLift * breath);
            SetLocalY(_shoulderR, _shoulderRRestY + _data.ShoulderLift * breath);
        }

        // 시트(three.js, 오른손 좌표계)의 X→Y→Z 순서 회전을 Unity로 옮긴다.
        // FBX 임포트가 X축을 뒤집으므로 X 회전은 그대로, Y·Z 회전은 부호를 바꾼다.
        private void SetRotation(int index, float x, float y, float z)
        {
            Quaternion q = Quaternion.AngleAxis(x, Vector3.right)
                         * Quaternion.AngleAxis(-y, Vector3.up)
                         * Quaternion.AngleAxis(-z, Vector3.forward);
            _rotated[index].localRotation = _restRotations[index] * q;
        }

        private Vector3 TrembleOffset()
        {
            if (_trembleAmplitude <= 0f) return Vector3.zero;

            float t = Time.time * _trembleFrequency;
            // x와 z가 같이 움직이면 대각선으로만 흔들려서, 노이즈의 다른 줄을 읽어 서로 엇갈리게 한다.
            float x = Mathf.PerlinNoise(t, 0f) * 2f - 1f;
            float z = Mathf.PerlinNoise(0f, t) * 2f - 1f;
            return new Vector3(x, 0f, z) * _trembleAmplitude;
        }

        private static void SetLocalY(Transform t, float y)
        {
            Vector3 p = t.localPosition;
            p.y = y;
            t.localPosition = p;
        }

        private static Transform FindDeep(Transform parent, string name)
        {
            if (parent.name == name) return parent;
            for (int i = 0; i < parent.childCount; i++)
            {
                Transform found = FindDeep(parent.GetChild(i), name);
                if (found != null) return found;
            }
            return null;
        }
    }
}
