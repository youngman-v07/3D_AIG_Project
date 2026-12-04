using System;
using System.Collections;
using BossRaid.Boss;
using UnityEngine;
using UnityEngine.InputSystem;

namespace BossRaid.UI
{
    // 변신 컷신 동안 조작을 막고 카메라를 장면마다 옮긴다. 장면의 순서와 시간은 KnightPhase가 정한다.
    public class KnightCutscene : MonoBehaviour
    {
        [Serializable]
        private class Shot
        {
            // 중앙에서 플레이어 쪽을 +Z로 본 좌표라, 어느 방향에서 전환해도 같은 구도가 나온다.
            [SerializeField] private Vector3 _offset;
            [SerializeField] private float _lookHeight;

            public Shot(Vector3 offset, float lookHeight)
            {
                _offset = offset;
                _lookHeight = lookHeight;
            }

            public Vector3 Offset => _offset;
            public float LookHeight => _lookHeight;
        }

        private const float MinSqrDistance = 0.0001f;

        [SerializeField] private KnightPhase _phase;
        [SerializeField] private Transform _camera;
        [SerializeField] private Transform _player;
        // A의 코드를 고치지 않고 입력을 막기 위해 컴포넌트를 통째로 끈다.
        [SerializeField] private Behaviour[] _blocked;
        [SerializeField] private Vector3 _arenaCenter = Vector3.zero;
        // CutsceneStep 순서: 쓰러짐, 구체, 등장, 하울링, 검 물기.
        [SerializeField] private Shot[] _shots =
        {
            new Shot(new Vector3(7f, 4f, 9f), 1.5f),
            new Shot(new Vector3(9f, 5f, 14f), 3f),
            new Shot(new Vector3(5f, 3f, 10f), 2f),
            new Shot(new Vector3(26f, 18f, 14f), 1f),
            new Shot(new Vector3(-5f, 3f, 9f), 2f)
        };
        [SerializeField] private float _blendSpeed = 4f;
        [SerializeField] private Key _skipKey = Key.Space;
        [SerializeField] private GameObject _skipHint;

        private Quaternion _frame;
        private Shot _shot;
        private bool _playing;
        private bool _canSkip;
        private bool _snap;
        private Coroutine _restoreRoutine;

        private void Awake()
        {
            if (_skipHint != null) _skipHint.SetActive(false);
        }

        private void OnEnable()
        {
            _phase.OnCutsceneStarted += HandleStarted;
            _phase.OnStepStarted += HandleStep;
            _phase.OnCutsceneFinished += HandleFinished;
        }

        private void OnDisable()
        {
            _phase.OnCutsceneStarted -= HandleStarted;
            _phase.OnStepStarted -= HandleStep;
            _phase.OnCutsceneFinished -= HandleFinished;

            // 꺼지면 복원 코루틴이 돌 수 없으므로 바로 되돌린다.
            if (_playing || _restoreRoutine != null)
            {
                _playing = false;
                _restoreRoutine = null;
                SetBlocked(false);
            }
        }

        private void Update()
        {
            if (!_playing || !_canSkip) return;

            Keyboard keyboard = Keyboard.current;
            if (keyboard != null && keyboard[_skipKey].wasPressedThisFrame) _phase.RequestSkip();
        }

        private void LateUpdate()
        {
            if (!_playing || _shot == null) return;

            Vector3 position = _arenaCenter + _frame * _shot.Offset;
            Quaternion rotation = Quaternion.LookRotation(_arenaCenter + Vector3.up * _shot.LookHeight - position);
            float t = _snap ? 1f : 1f - Mathf.Exp(-_blendSpeed * Time.deltaTime);
            _snap = false;
            _camera.SetPositionAndRotation(
                Vector3.Lerp(_camera.position, position, t),
                Quaternion.Slerp(_camera.rotation, rotation, t));
        }

        private void HandleStarted(bool canSkip)
        {
            if (_restoreRoutine != null) StopCoroutine(_restoreRoutine);
            _restoreRoutine = null;

            Vector3 toPlayer = _player.position - _arenaCenter;
            toPlayer.y = 0f;
            _frame = toPlayer.sqrMagnitude > MinSqrDistance ? Quaternion.LookRotation(toPlayer) : Quaternion.identity;

            _playing = true;
            _canSkip = canSkip;
            _shot = null;
            _snap = true;
            SetBlocked(true);
            if (_skipHint != null) _skipHint.SetActive(canSkip);
        }

        private void HandleStep(CutsceneStep step, float duration)
        {
            int index = (int)step;
            if (index < _shots.Length) _shot = _shots[index];
        }

        private void HandleFinished()
        {
            _playing = false;
            if (_skipHint != null) _skipHint.SetActive(false);
            _restoreRoutine = StartCoroutine(RestoreNextFrame());
        }

        // 같은 프레임에 켜면 건너뛰기에 쓴 Space를 A의 이동 코드가 다시 읽어 구르기가 나간다.
        private IEnumerator RestoreNextFrame()
        {
            yield return null;
            SetBlocked(false);
            _restoreRoutine = null;
        }

        private void SetBlocked(bool blocked)
        {
            foreach (Behaviour behaviour in _blocked)
            {
                if (behaviour != null) behaviour.enabled = !blocked;
            }
        }
    }
}
