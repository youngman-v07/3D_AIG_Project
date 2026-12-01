using System;
using UnityEngine;

namespace BossRaid.Boss
{
    // 포즈 값 배열의 순서. 각도는 모델 시트 기준(도), ModelY는 m.
    // 새 채널은 맨 끝에만 붙인다. 기존 클립 에셋의 값 배열은 그대로 두고 모자란 채널을 0으로 읽기 때문이다.
    public enum MotionChannel
    {
        TorsoX, TorsoY, TorsoZ, ModelY,
        ArmLX, ArmLZ, ArmRX, ArmRZ,
        ElbowLX, ElbowLZ, ElbowRX, ElbowRZ,
        WristLX, WristLY, WristLZ, WristRX, WristRY, WristRZ,
        HipLX, HipRX, KneeLX, KneeRX, HockLX, HockRX,
        ModelPitch
    }

    public enum MotionClipId { Slam, Swing, Charge, ChargeWall, Flinch, RockThrow, Summon, Crouch, Roar, Death }

    [Serializable]
    public class MotionKey
    {
        [SerializeField] private float _time;
        [SerializeField] private float[] _values;

        public float Time => _time;
        public float[] Values => _values;
    }

    [Serializable]
    public class MotionClip
    {
        [SerializeField] private float _duration;
        // 패턴의 실제 예고 시간이 시트 값과 다르면 이 구간만 늘리거나 줄여 타격 순간을 맞춘다.
        [SerializeField] private float _telegraphEnd;
        [SerializeField] private MotionKey[] _keys;
        // 웅크림·쓰러짐처럼 끝난 뒤에도 그 자세로 머물러야 하는 클립. Stop을 부를 때까지 마지막 자세를 유지한다.
        [SerializeField] private bool _holdLastPose;

        public float Duration => _duration;
        public float TelegraphEnd => _telegraphEnd;
        public bool HoldLastPose => _holdLastPose;

        public void Sample(float time, float[] result)
        {
            Array.Clear(result, 0, result.Length);
            if (_keys == null || _keys.Length == 0) return;

            int i = 0;
            while (i < _keys.Length - 1 && time > _keys[i + 1].Time) i++;
            int j = Mathf.Min(i + 1, _keys.Length - 1);
            MotionKey a = _keys[i];
            MotionKey b = _keys[j];
            float span = b.Time - a.Time;
            float u = span > 0f ? Mathf.Clamp01((time - a.Time) / span) : 1f;

            // 키마다 멈췄다 다시 출발하면 뻣뻣해 보여서, 키를 지나가는 속도를 이어 주는 에르미트 곡선으로 보간한다.
            float u2 = u * u, u3 = u2 * u;
            float h00 = 2f * u3 - 3f * u2 + 1f;
            float h10 = u3 - 2f * u2 + u;
            float h01 = -2f * u3 + 3f * u2;
            float h11 = u3 - u2;
            int count = Mathf.Min(result.Length, Mathf.Min(a.Values.Length, b.Values.Length));
            for (int c = 0; c < count; c++)
            {
                float ma = Tangent(i, c) * span;
                float mb = Tangent(j, c) * span;
                result[c] = h00 * a.Values[c] + h10 * ma + h01 * b.Values[c] + h11 * mb;
            }
        }

        // 꺾이는 키(극값)와 멈춰 있는 키는 기울기를 0으로 두어, 곡선이 키 값을 넘어 튀어나가지 않게 한다.
        private float Tangent(int k, int channel)
        {
            if (k <= 0 || k >= _keys.Length - 1) return 0f;
            MotionKey prev = _keys[k - 1], key = _keys[k], next = _keys[k + 1];
            if (channel >= prev.Values.Length || channel >= next.Values.Length) return 0f;
            if (key.Time <= prev.Time || next.Time <= key.Time) return 0f;

            float before = key.Values[channel] - prev.Values[channel];
            float after = next.Values[channel] - key.Values[channel];
            if (before * after <= 0f) return 0f;

            float slope = (next.Values[channel] - prev.Values[channel]) / (next.Time - prev.Time);
            // 기울기가 이웃 구간보다 가파르면 곡선이 넘쳐 나가므로 양쪽 구간 기울기의 3배로 제한한다.
            float limit = 3f * Mathf.Min(Mathf.Abs(before / (key.Time - prev.Time)), Mathf.Abs(after / (next.Time - key.Time)));
            return Mathf.Clamp(slope, -limit, limit);
        }
    }

    // 골렘 보스 모션 값. 모델 시트(골렘 보스 모델 시트)의 키프레임과 걷기·숨쉬기 수치를 그대로 옮긴다.
    [CreateAssetMenu(menuName = "BossRaid/Boss Motion Data", fileName = "BossMotionData")]
    public class BossMotionData : ScriptableObject
    {
        [Header("Attack clips")]
        [SerializeField] private MotionClip _slam;
        [SerializeField] private MotionClip _swing;
        [SerializeField] private MotionClip _charge;
        [SerializeField] private MotionClip _chargeWall;
        [SerializeField] private MotionClip _flinch;

        [Header("Phase clips")]
        [SerializeField] private MotionClip _rockThrow;
        [SerializeField] private MotionClip _summon;
        [SerializeField] private MotionClip _crouch;
        [SerializeField] private MotionClip _roar;
        [SerializeField] private MotionClip _death;

        [Header("Walk")]
        [SerializeField] private float _walkCycle = 1.8f;
        [SerializeField, Range(0.1f, 0.9f)] private float _stance = 0.7f;
        // 한 주기 동안 앞으로 나아가는 거리. 이동 거리로 주기를 진행해 손발이 미끄러지지 않게 한다.
        [SerializeField] private float _strideLength = 4.5f;
        [SerializeField] private Vector2 _armSwing = new Vector2(-18f, 14f);
        [SerializeField] private float _elbowLift = 40f;
        [SerializeField] private float _wristLift = 25f;
        [SerializeField] private float _wristCushion = 12f;
        [SerializeField] private float _cushionDown = 0.12f;
        [SerializeField] private float _cushionUp = 0.4f;
        [SerializeField] private Vector2 _legSwing = new Vector2(-14f, 14f);
        [SerializeField] private float _kneeLift = 28f;
        [SerializeField] private float _hockLift = 32f;
        [SerializeField] private float _dipDepth = 0.07f;
        [SerializeField] private float _dipDown = 0.18f;
        [SerializeField] private float _dipUp = 0.72f;
        [SerializeField] private float _restDrop = 0.02f;
        [SerializeField] private float _lean = 5f;
        [SerializeField] private float _leanNod = 1.5f;
        [SerializeField] private float _sway = 5f;
        [SerializeField] private float _roll = 2f;
        // 큰 몸이 관성으로 늦게 따라오는 느낌을 주려고, 흔들림·기울기를 걸음보다 주기 비율만큼 늦춘다.
        [SerializeField, Range(0f, 0.5f)] private float _swayLag = 0.12f;
        [SerializeField, Range(0f, 0.5f)] private float _rollLag = 0.05f;
        // 이 속도 이상이면 걷기 자세를 100% 쓴다. 그 아래에서는 대기 자세와 섞는다.
        [SerializeField] private float _fullWalkSpeed = 1.0f;

        [Header("Idle breathing")]
        [SerializeField] private float _breathPeriod = 2.2f;
        [SerializeField] private float _breathLift = 0.035f;
        [SerializeField] private float _breathScale = 0.01f;
        [SerializeField] private float _shoulderLift = 0.03f;

        [Header("Blending")]
        [SerializeField] private float _blendTime = 0.15f;

        [Header("Overlap")]
        // 어깨 → 팔꿈치 → 손목 순으로 이만큼씩 늦게 따라가, 관절이 한꺼번에 움직이는 로봇 같은 느낌을 없앤다.
        [SerializeField] private float _overlapDelay = 0.03f;

        public float WalkCycle => _walkCycle;
        public float Stance => _stance;
        public float StrideLength => _strideLength;
        public Vector2 ArmSwing => _armSwing;
        public float ElbowLift => _elbowLift;
        public float WristLift => _wristLift;
        public float WristCushion => _wristCushion;
        public float CushionDown => _cushionDown;
        public float CushionUp => _cushionUp;
        public Vector2 LegSwing => _legSwing;
        public float KneeLift => _kneeLift;
        public float HockLift => _hockLift;
        public float DipDepth => _dipDepth;
        public float DipDown => _dipDown;
        public float DipUp => _dipUp;
        public float RestDrop => _restDrop;
        public float Lean => _lean;
        public float LeanNod => _leanNod;
        public float Sway => _sway;
        public float Roll => _roll;
        public float SwayLag => _swayLag;
        public float RollLag => _rollLag;
        public float FullWalkSpeed => _fullWalkSpeed;
        public float BreathPeriod => _breathPeriod;
        public float BreathLift => _breathLift;
        public float BreathScale => _breathScale;
        public float ShoulderLift => _shoulderLift;
        public float BlendTime => _blendTime;
        public float OverlapDelay => _overlapDelay;

        public MotionClip GetClip(MotionClipId id)
        {
            switch (id)
            {
                case MotionClipId.Slam: return _slam;
                case MotionClipId.Swing: return _swing;
                case MotionClipId.Charge: return _charge;
                case MotionClipId.ChargeWall: return _chargeWall;
                case MotionClipId.RockThrow: return _rockThrow;
                case MotionClipId.Summon: return _summon;
                case MotionClipId.Crouch: return _crouch;
                case MotionClipId.Roar: return _roar;
                case MotionClipId.Death: return _death;
                default: return _flinch;
            }
        }
    }
}
