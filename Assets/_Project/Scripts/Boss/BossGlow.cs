using BossRaid.Common;
using UnityEngine;

namespace BossRaid.Boss
{
    // 코어·눈·균열·수정의 발광을 페이즈에 맞춰 바꾼다. 소환 직전에는 점점 밝게 맥동하고, 광폭화 때는 붉게 물든다.
    // 머티리얼 에셋은 다른 보스·미니언과 공유하므로 MaterialPropertyBlock으로 렌더러별로만 바꾼다.
    [RequireComponent(typeof(BossPhase))]
    public class BossGlow : MonoBehaviour
    {
        private const float TwoPi = Mathf.PI * 2f;

        private static readonly int BaseColorId = Shader.PropertyToID("_BaseColor");
        private static readonly int EmissionColorId = Shader.PropertyToID("_EmissionColor");

        [SerializeField] private Renderer[] _renderers;
        [SerializeField] private BossHitFlash _hitFlash;
        [SerializeField] private float _chargeBrightness = 2.5f;
        // 기 모으기 동안 맥동 속도(초당 횟수)가 처음 값에서 끝 값으로 빨라진다.
        [SerializeField] private float _chargePulseRateStart = 1f;
        [SerializeField] private float _chargePulseRateEnd = 6f;
        [SerializeField, Range(0f, 1f)] private float _chargePulseAmount = 0.3f;
        // 기를 다 모은 뒤 원래 밝기로 돌아오는 시간. 소환 모션 동안 빛이 퍼져 나가는 느낌을 준다.
        [SerializeField] private float _chargeReleaseTime = 0.8f;
        // 원래 밝기를 유지한 채 색만 바꾸도록, 렌더러마다 원래 색의 가장 큰 성분을 곱해서 쓴다.
        [SerializeField] private Color _enragedTint = new Color(1f, 0.12f, 0.06f);
        [SerializeField] private float _enragedPulseRate = 0.8f;
        [SerializeField, Range(0f, 1f)] private float _enragedPulseAmount = 0.15f;
        // 쓰러지는 동안 빛이 꺼져 가야 "생명이 다했다"가 읽힌다. Death 모션 길이에 맞춘다.
        [SerializeField] private float _deathFadeTime = 2.5f;

        private BossPhase _phase;
        private Health _health;
        private float _deathStart = float.PositiveInfinity;
        private MaterialPropertyBlock _block;
        private Color[] _baseColors, _emissionColors, _redBaseColors, _redEmissionColors;
        private bool _blocksApplied;

        private float _chargeStart = float.NegativeInfinity;
        private float _chargeDuration;
        // 광폭화 전에는 "시작 시각 이후"가 참이 되지 않도록 무한대로 둔다.
        private float _enrageStart = float.PositiveInfinity;
        private float _enrageDuration;
        private float _pulsePhase;

        private void Awake()
        {
            _phase = GetComponent<BossPhase>();
            _health = GetComponent<Health>();
            _block = new MaterialPropertyBlock();
            _baseColors = new Color[_renderers.Length];
            _emissionColors = new Color[_renderers.Length];
            _redBaseColors = new Color[_renderers.Length];
            _redEmissionColors = new Color[_renderers.Length];
            for (int i = 0; i < _renderers.Length; i++)
            {
                Material material = _renderers[i].sharedMaterial;
                _baseColors[i] = material.GetColor(BaseColorId);
                _emissionColors[i] = material.GetColor(EmissionColorId);
                _redBaseColors[i] = Retint(_baseColors[i]);
                _redEmissionColors[i] = Retint(_emissionColors[i]);
            }
        }

        private void OnEnable()
        {
            _phase.OnChargeStarted += HandleChargeStarted;
            _phase.OnEnrageStarted += HandleEnrageStarted;
            _health.OnDeath += HandleDeath;
        }

        private void OnDisable()
        {
            _phase.OnChargeStarted -= HandleChargeStarted;
            _phase.OnEnrageStarted -= HandleEnrageStarted;
            _health.OnDeath -= HandleDeath;
        }

        private void HandleDeath()
        {
            _deathStart = Time.time;
        }

        private void HandleChargeStarted(float duration)
        {
            _chargeStart = Time.time;
            _chargeDuration = duration;
        }

        private void HandleEnrageStarted(float duration)
        {
            _enrageStart = Time.time;
            _enrageDuration = duration;
        }

        private void LateUpdate()
        {
            // 플래시 머티리얼에도 블록이 걸려 흰색이 물들므로, 플래시 동안은 블록을 걷어 둔다.
            if (_hitFlash != null && _hitFlash.IsFlashing)
            {
                ClearBlocks();
                return;
            }

            float chargeElapsed = Time.time - _chargeStart;
            bool charging = chargeElapsed < _chargeDuration + _chargeReleaseTime;
            bool enraged = Time.time >= _enrageStart;
            bool dying = Time.time >= _deathStart;
            // 아무 연출도 없을 때는 블록을 걸지 않아 원래 머티리얼 그대로 그린다.
            if (!charging && !enraged && !dying)
            {
                ClearBlocks();
                return;
            }

            float brightness = 1f;
            float pulseRate = 0f;
            float pulseAmount = 0f;
            if (charging)
            {
                float charge = Mathf.Clamp01(chargeElapsed / _chargeDuration);
                float release = Mathf.Clamp01((chargeElapsed - _chargeDuration) / _chargeReleaseTime);
                brightness = Mathf.Lerp(1f, _chargeBrightness, charge * (1f - release));
                pulseRate = Mathf.Lerp(_chargePulseRateStart, _chargePulseRateEnd, charge);
                pulseAmount = _chargePulseAmount * (1f - release);
            }

            float red = 0f;
            if (enraged)
            {
                red = _enrageDuration > 0f ? Mathf.Clamp01((Time.time - _enrageStart) / _enrageDuration) : 1f;
                pulseRate = _enragedPulseRate;
                pulseAmount = _enragedPulseAmount;
            }

            // 맥동 속도가 바뀌어도 밝기가 튀지 않도록 시각이 아니라 누적 위상으로 sin을 잰다.
            _pulsePhase += pulseRate * Time.deltaTime * TwoPi;
            float pulse = 1f + pulseAmount * Mathf.Sin(_pulsePhase);
            float life = dying ? 1f - Mathf.Clamp01((Time.time - _deathStart) / _deathFadeTime) : 1f;
            ApplyBlocks(red, brightness * pulse * life);
        }

        private void ApplyBlocks(float red, float emissionScale)
        {
            for (int i = 0; i < _renderers.Length; i++)
            {
                _renderers[i].GetPropertyBlock(_block);
                _block.SetColor(BaseColorId, Color.Lerp(_baseColors[i], _redBaseColors[i], red));
                _block.SetColor(EmissionColorId, Color.Lerp(_emissionColors[i], _redEmissionColors[i], red) * emissionScale);
                _renderers[i].SetPropertyBlock(_block);
            }
            _blocksApplied = true;
        }

        private void ClearBlocks()
        {
            if (!_blocksApplied) return;

            for (int i = 0; i < _renderers.Length; i++) _renderers[i].SetPropertyBlock(null);
            _blocksApplied = false;
        }

        private Color Retint(Color original)
        {
            Color tinted = _enragedTint * original.maxColorComponent;
            tinted.a = original.a;
            return tinted;
        }
    }
}
