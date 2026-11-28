using System;
using UnityEngine;

namespace BossRaid.Boss
{
    // 포즈 값 배열의 순서. 각도는 모델 시트 기준(도), ModelY는 m.
    public enum MotionChannel
    {
        TorsoX, TorsoY, TorsoZ, ModelY,
        ArmLX, ArmLZ, ArmRX, ArmRZ,
        ElbowLX, ElbowLZ, ElbowRX, ElbowRZ,
        WristLX, WristLY, WristLZ, WristRX, WristRY, WristRZ,
        HipLX, HipRX, KneeLX, KneeRX, HockLX, HockRX
    }

    public enum MotionClipId { Slam, Swing, Charge, ChargeWall, Flinch }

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

        public float Duration => _duration;
        public float TelegraphEnd => _telegraphEnd;

        public void Sample(float time, float[] result)
        {
            Array.Clear(result, 0, result.Length);
            if (_keys == null || _keys.Length == 0) return;

            int i = 0;
            while (i < _keys.Length - 1 && time > _keys[i + 1].Time) i++;
            MotionKey a = _keys[i];
            MotionKey b = _keys[Mathf.Min(i + 1, _keys.Length - 1)];
            float span = b.Time - a.Time;
            float u = span > 0f ? Mathf.Clamp01((time - a.Time) / span) : 1f;
            u = u * u * (3f - 2f * u);
            for (int c = 0; c < result.Length; c++)
            {
                result[c] = Mathf.Lerp(a.Values[c], b.Values[c], u);
            }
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

        public MotionClip GetClip(MotionClipId id)
        {
            switch (id)
            {
                case MotionClipId.Slam: return _slam;
                case MotionClipId.Swing: return _swing;
                case MotionClipId.Charge: return _charge;
                case MotionClipId.ChargeWall: return _chargeWall;
                default: return _flinch;
            }
        }
    }
}
