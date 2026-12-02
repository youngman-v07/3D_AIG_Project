using System.Collections;
using BossRaid.Boss;
using UnityEngine;

namespace BossRaid.UI
{
    // 검은 늑대가 나타날 때 하늘·햇빛·안개를 붉게 바꾸고 달을 띄운다. 재시작하면 씬 설정이 다시 불려 원래대로다.
    public class RedMoonSky : MonoBehaviour
    {
        private static readonly int TintId = Shader.PropertyToID("_Tint");
        private static readonly int ExposureId = Shader.PropertyToID("_Exposure");

        [SerializeField] private KnightPhase _phase;
        [SerializeField] private Light _sun;
        [SerializeField] private Transform _moon;
        [SerializeField] private float _moonRise = 15f;
        [SerializeField] private float _transitionTime = 3f;
        [SerializeField] private Color _skyTint = new Color(0.55f, 0.12f, 0.12f, 0.5f);
        [SerializeField] private float _skyExposure = 0.55f;
        [SerializeField] private Color _sunColor = new Color(1f, 0.32f, 0.28f);
        [SerializeField] private float _sunIntensity = 0.9f;
        [SerializeField] private Color _fogColor = new Color(0.17f, 0.05f, 0.06f);
        [SerializeField] private Color _ambientSkyColor = new Color(0.3f, 0.12f, 0.16f);
        [SerializeField] private Color _ambientEquatorColor = new Color(0.24f, 0.1f, 0.11f);
        [SerializeField] private Color _ambientGroundColor = new Color(0.1f, 0.05f, 0.05f);

        private Material _originalSky;
        private Material _sky;
        private Coroutine _routine;
        private Vector3 _moonPosition;
        private Color _startTint, _startSun, _startFog, _startAmbientSky, _startAmbientEquator, _startAmbientGround;
        private float _startExposure, _startSunIntensity;

        private void Awake()
        {
            // 머티리얼 에셋은 바꾸지 않고 복사본의 색을 바꾼다.
            _originalSky = RenderSettings.skybox;
            _sky = new Material(_originalSky);
            RenderSettings.skybox = _sky;
            _moonPosition = _moon.position;
            _moon.gameObject.SetActive(false);
        }

        private void OnEnable()
        {
            _phase.OnStepStarted += HandleStep;
        }

        private void OnDisable()
        {
            _phase.OnStepStarted -= HandleStep;
        }

        private void OnDestroy()
        {
            if (_sky == null) return;
            if (RenderSettings.skybox == _sky) RenderSettings.skybox = _originalSky;
            Destroy(_sky);
        }

        // 길이가 0이면 컷신을 건너뛴 것이라 바로 끝 상태로 만든다.
        private void HandleStep(CutsceneStep step, float duration)
        {
            if (step != CutsceneStep.Emerge) return;

            if (_routine != null) StopCoroutine(_routine);
            else Capture();
            _routine = null;
            _moon.gameObject.SetActive(true);

            if (duration <= 0f) Apply(1f);
            else _routine = StartCoroutine(Transition());
        }

        private IEnumerator Transition()
        {
            float elapsed = 0f;
            while (elapsed < _transitionTime)
            {
                elapsed += Time.deltaTime;
                Apply(Mathf.Clamp01(elapsed / _transitionTime));
                yield return null;
            }
        }

        private void Capture()
        {
            _startTint = _sky.GetColor(TintId);
            _startExposure = _sky.GetFloat(ExposureId);
            _startSun = _sun.color;
            _startSunIntensity = _sun.intensity;
            _startFog = RenderSettings.fogColor;
            _startAmbientSky = RenderSettings.ambientSkyColor;
            _startAmbientEquator = RenderSettings.ambientEquatorColor;
            _startAmbientGround = RenderSettings.ambientGroundColor;
        }

        private void Apply(float t)
        {
            _sky.SetColor(TintId, Color.Lerp(_startTint, _skyTint, t));
            _sky.SetFloat(ExposureId, Mathf.Lerp(_startExposure, _skyExposure, t));
            _sun.color = Color.Lerp(_startSun, _sunColor, t);
            _sun.intensity = Mathf.Lerp(_startSunIntensity, _sunIntensity, t);
            RenderSettings.fogColor = Color.Lerp(_startFog, _fogColor, t);
            RenderSettings.ambientSkyColor = Color.Lerp(_startAmbientSky, _ambientSkyColor, t);
            RenderSettings.ambientEquatorColor = Color.Lerp(_startAmbientEquator, _ambientEquatorColor, t);
            RenderSettings.ambientGroundColor = Color.Lerp(_startAmbientGround, _ambientGroundColor, t);
            _moon.position = _moonPosition + Vector3.down * (_moonRise * (1f - t));
        }
    }
}
