using BossRaid.Boss;
using System;
using System.Collections;
using BossRaid.Common;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UI;

namespace BossRaid.UI
{
    // 황제 컷신 동안 조작을 막고 관중·횃불·금빛 균열을 장면에 맞춘다. 장면의 순서와 시간은 EmperorPhase가 정한다.
    // 카메라는 A의 카메라 컴포넌트를 끄고 이 컷신이 직접 옮기며, 끝나면 다시 켠다(KnightCutscene과 같은 방식).
    public class EmperorCutscene : MonoBehaviour
    {
        // 컷신 단계(EmperorCutsceneStep 순서) 하나에 붙는 연출. 비워 두면 그 단계는 아무것도 하지 않는다.
        [Serializable]
        private class Beat
        {
            [SerializeField] private SoundId _sound;
            [SerializeField] private bool _playEffect;
            [SerializeField] private int _effectIndex;
            [SerializeField] private Vector3 _effectOffset;
            [SerializeField] private bool _useCamera;
            // 황제가 바라보는 방향을 +Z로 본 좌표라, 어디서 시작해도 같은 구도가 나온다.
            [SerializeField] private Vector3 _cameraOffset;
            [SerializeField] private float _lookHeight;
            // 초안 문구다. 설정이 확정되면 인스펙터에서 바꾼다.
            [SerializeField, TextArea] private string _subtitle;

            public SoundId Sound => _sound;
            public bool PlayEffect => _playEffect;
            public int EffectIndex => _effectIndex;
            public Vector3 EffectOffset => _effectOffset;
            public bool UseCamera => _useCamera;
            public Vector3 CameraOffset => _cameraOffset;
            public float LookHeight => _lookHeight;
            public string Subtitle => _subtitle;
        }

        private const float MinSqrDistance = 0.0001f;

        [SerializeField] private EmperorPhase _phase;
        [SerializeField] private GameManager _gameManager;
        [SerializeField] private PlayerInputLock _inputLock;
        [SerializeField] private CrowdAmbience _crowd;
        // 2→3 전환에서 켜져 사망 컷신에서 사라지는 구역 표시.
        [SerializeField] private GameObject[] _sectorCracks;
        [SerializeField] private Key _skipKey = Key.Space;
        [SerializeField] private GameObject _skipHint;
        [SerializeField] private Beat[] _beats;
        [SerializeField] private EffectPlayer _effects;
        [SerializeField] private Transform _camera;
        // A의 코드를 고치지 않고 카메라를 넘겨받기 위해 컴포넌트를 통째로 끈다.
        [SerializeField] private Behaviour[] _cameraBlocked;
        [SerializeField] private float _blendSpeed = 4f;
        [SerializeField] private Text _subtitleText;
        [SerializeField, Min(0f)] private float _subtitleHold = 1.5f;

        private bool _playing;
        private bool _canSkip;
        private Beat _shot;
        private bool _snap;
        private Coroutine _subtitleRoutine;
        private Coroutine _restoreRoutine;

        private void Awake()
        {
            if (_skipHint != null) _skipHint.SetActive(false);
            if (_subtitleText != null) _subtitleText.gameObject.SetActive(false);
            SetCracks(false);
        }

        private void OnEnable()
        {
            _phase.OnCutsceneStarted += HandleStarted;
            _phase.OnStepStarted += HandleStep;
            _phase.OnCutsceneFinished += HandleFinished;
            _gameManager.OnGameEnded += HandleGameEnded;
        }

        private void OnDisable()
        {
            _phase.OnCutsceneStarted -= HandleStarted;
            _phase.OnStepStarted -= HandleStep;
            _phase.OnCutsceneFinished -= HandleFinished;
            _gameManager.OnGameEnded -= HandleGameEnded;
            // 꺼지면 복원 코루틴이 돌 수 없으므로 바로 되돌린다.
            if (_playing || _restoreRoutine != null)
            {
                _restoreRoutine = null;
                SetCameraBlocked(false);
            }
            _playing = false;
            _shot = null;
            _subtitleRoutine = null;
        }

        private void LateUpdate()
        {
            if (!_playing || _shot == null || _camera == null) return;

            Vector3 focus = _phase.transform.position;
            Vector3 forward = _phase.transform.forward;
            forward.y = 0f;
            Quaternion frame = forward.sqrMagnitude > MinSqrDistance ? Quaternion.LookRotation(forward) : Quaternion.identity;

            Vector3 position = focus + frame * _shot.CameraOffset;
            Quaternion rotation = Quaternion.LookRotation(focus + Vector3.up * _shot.LookHeight - position);
            float t = _snap ? 1f : 1f - Mathf.Exp(-_blendSpeed * Time.deltaTime);
            _snap = false;
            _camera.SetPositionAndRotation(
                Vector3.Lerp(_camera.position, position, t),
                Quaternion.Slerp(_camera.rotation, rotation, t));
        }

        private void Update()
        {
            if (!_playing || !_canSkip) return;

            Keyboard keyboard = Keyboard.current;
            if (keyboard != null && keyboard[_skipKey].wasPressedThisFrame) _phase.RequestSkip();
        }

        private void HandleStarted(bool canSkip)
        {
            _playing = true;
            _canSkip = canSkip;
            if (_restoreRoutine != null) StopCoroutine(_restoreRoutine);
            _restoreRoutine = null;
            _shot = null;
            _snap = true;
            SetCameraBlocked(true);
            _inputLock.Lock();
            if (_skipHint != null) _skipHint.SetActive(canSkip);
        }

        // 길이가 0이면 컷신을 건너뛴 것이라 소리 없이 끝 상태로 맞춘다.
        private void HandleStep(EmperorCutsceneStep step, float duration)
        {
            bool animated = duration > 0f;
            ApplyBeat(step, duration);
            switch (step)
            {
                case EmperorCutsceneStep.Walk:
                case EmperorCutsceneStep.Clap:
                    if (animated) _crowd.Cheer();
                    break;
                case EmperorCutsceneStep.Roar:
                case EmperorCutsceneStep.Dust:
                    _crowd.Silence();
                    break;
                case EmperorCutsceneStep.Darkness:
                    _crowd.SetTorches(false, animated);
                    SetCracks(true);
                    break;
                case EmperorCutsceneStep.Relight:
                    _crowd.SetTorches(true, animated);
                    SetCracks(false);
                    _crowd.Murmur();
                    break;
            }
        }

        private void ApplyBeat(EmperorCutsceneStep step, float duration)
        {
            int index = (int)step;
            if (_beats == null || index >= _beats.Length || _beats[index] == null) return;

            Beat beat = _beats[index];
            if (beat.UseCamera) _shot = beat;
            ShowSubtitle(beat.Subtitle, duration);
            // 건너뛴 단계(길이 0)는 이미 지나간 장면이라 소리와 이펙트는 내지 않는다.
            if (duration <= 0f) return;

            if (beat.Sound != SoundId.None && AudioManager.Instance != null)
            {
                AudioManager.Instance.Play(beat.Sound, _phase.transform.position);
            }
            if (beat.PlayEffect && _effects != null)
            {
                _effects.Play(beat.EffectIndex, _phase.transform.position + _phase.transform.rotation * beat.EffectOffset);
            }
        }

        private void ShowSubtitle(string text, float duration)
        {
            if (_subtitleText == null) return;

            if (_subtitleRoutine != null) StopCoroutine(_subtitleRoutine);
            _subtitleRoutine = null;
            bool hasText = !string.IsNullOrEmpty(text);
            _subtitleText.gameObject.SetActive(hasText && duration > 0f);
            if (!hasText || duration <= 0f) return;

            _subtitleText.text = text;
            _subtitleRoutine = StartCoroutine(HideSubtitleAfter(duration + _subtitleHold));
        }

        private IEnumerator HideSubtitleAfter(float seconds)
        {
            yield return new WaitForSeconds(seconds);
            _subtitleText.gameObject.SetActive(false);
            _subtitleRoutine = null;
        }

        private void HandleFinished()
        {
            _playing = false;
            _shot = null;
            if (_subtitleRoutine != null) StopCoroutine(_subtitleRoutine);
            _subtitleRoutine = null;
            if (_subtitleText != null) _subtitleText.gameObject.SetActive(false);
            _restoreRoutine = StartCoroutine(RestoreNextFrame());
            if (_skipHint != null) _skipHint.SetActive(false);
            // 게임이 끝난 뒤에는 결과 화면이 입력을 막으므로 여기서 풀면 결과 화면 위에서 조작이 살아난다.
            if (!_gameManager.IsGameOver) _inputLock.Unlock();
        }

        // 플레이어가 죽으면 꺼진 횃불과 금빛 균열이 재시작 전까지 남지 않게 되돌린다.
        private void HandleGameEnded(bool won)
        {
            if (won) return;

            _crowd.SetTorches(true, false);
            SetCracks(false);
        }

        // 같은 프레임에 켜면 건너뛰기에 쓴 Space를 A의 이동 코드가 다시 읽어 구르기가 나간다.
        private IEnumerator RestoreNextFrame()
        {
            yield return null;
            SetCameraBlocked(false);
            _restoreRoutine = null;
        }

        private void SetCameraBlocked(bool blocked)
        {
            if (_cameraBlocked == null) return;

            foreach (Behaviour behaviour in _cameraBlocked)
            {
                if (behaviour != null) behaviour.enabled = !blocked;
            }
        }

        private void SetCracks(bool visible)
        {
            foreach (GameObject crack in _sectorCracks)
            {
                if (crack != null) crack.SetActive(visible);
            }
        }
    }
}
