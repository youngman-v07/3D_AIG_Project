using System;
using System.Collections;
using UnityEngine;

namespace BossRaid.UI
{
    // 카메라 한 컷. 기준점에서 바라볼 대상 쪽을 앞(+Z)으로 둔 좌표라, 플레이어가 어디에 서 있어도 같은 구도가 나온다.
    [Serializable]
    public class CinematicShot
    {
        [SerializeField] private Transform _anchor;
        // 비워 두면 기준점이 바라보는 방향을 앞으로 쓴다.
        [SerializeField] private Transform _frameToward;
        // 비워 두면 기준점을 본다.
        [SerializeField] private Transform _lookAt;
        [SerializeField] private Vector3 _startOffset;
        [SerializeField] private Vector3 _endOffset;
        [SerializeField] private float _lookHeight = 1.5f;
        [SerializeField] private float _duration = 5f;

        public CinematicShot(Transform anchor, Transform frameToward, Transform lookAt,
            Vector3 startOffset, Vector3 endOffset, float lookHeight, float duration)
        {
            _anchor = anchor;
            _frameToward = frameToward;
            _lookAt = lookAt;
            _startOffset = startOffset;
            _endOffset = endOffset;
            _lookHeight = lookHeight;
            _duration = duration;
        }

        public Transform Anchor => _anchor;
        public Transform FrameToward => _frameToward;
        public Transform LookAt => _lookAt;
        public Vector3 StartOffset => _startOffset;
        public Vector3 EndOffset => _endOffset;
        public float LookHeight => _lookHeight;
        public float Duration => _duration;
    }

    // 위아래 검은 띠를 내리고 카메라를 컷마다 천천히 움직인다. 마지막 컷은 End()가 불릴 때까지 끝 구도에 머문다.
    public class StoryCinematic : MonoBehaviour
    {
        private const float MinSqrDistance = 0.0001f;

        [SerializeField] private Transform _camera;
        // A의 코드를 고치지 않고 조작·카메라 추적을 막기 위해 컴포넌트를 통째로 끈다.
        [SerializeField] private Behaviour[] _blocked;
        // HUD는 그리기만 끈다. 오브젝트를 끄면 이벤트 구독이 풀려 값이 어긋난다.
        [SerializeField] private Canvas[] _hiddenCanvases;
        [SerializeField] private RectTransform _topBar;
        [SerializeField] private RectTransform _bottomBar;
        [SerializeField, Range(0f, 0.3f)] private float _barSize = 0.12f;
        [SerializeField] private float _barTime = 0.6f;

        private Coroutine _routine;
        private bool _endRequested;
        private bool[] _blockedWasEnabled;

        public bool IsPlaying => _routine != null;

        private void Awake()
        {
            SetBars(0f);
        }

        private void OnDisable()
        {
            if (_routine == null) return;

            _routine = null;
            Restore();
        }

        public void Play(CinematicShot[] shots)
        {
            if (shots == null || shots.Length == 0 || _routine != null) return;

            _endRequested = false;
            _routine = StartCoroutine(PlayRoutine(shots));
        }

        public void End()
        {
            _endRequested = true;
        }

        private IEnumerator PlayRoutine(CinematicShot[] shots)
        {
            Block();

            float bar = 0f;
            for (int i = 0; i < shots.Length; i++)
            {
                CinematicShot shot = shots[i];
                bool last = i == shots.Length - 1;
                float elapsed = 0f;
                while (elapsed < shot.Duration || (last && !_endRequested))
                {
                    elapsed += Time.deltaTime;
                    bar = Mathf.MoveTowards(bar, 1f, Time.deltaTime / _barTime);
                    SetBars(bar);
                    ApplyShot(shot, Mathf.Clamp01(elapsed / shot.Duration));
                    if (!last && _endRequested) break;
                    yield return null;
                }
                if (_endRequested) break;
            }

            while (bar > 0f)
            {
                bar = Mathf.MoveTowards(bar, 0f, Time.deltaTime / _barTime);
                SetBars(bar);
                yield return null;
            }

            // 같은 프레임에 조작을 돌려주면 대사 넘김에 쓴 키를 이동 코드가 다시 읽을 수 있어 한 프레임 뒤에 켠다.
            yield return null;
            Restore();
            _routine = null;
        }

        // LateUpdate가 아닌 코루틴에서 옮겨도, 카메라 추적 컴포넌트를 꺼 두었으므로 덮어쓰이지 않는다.
        private void ApplyShot(CinematicShot shot, float progress)
        {
            if (shot.Anchor == null) return;

            Vector3 anchor = shot.Anchor.position;
            Vector3 forward = shot.FrameToward != null ? shot.FrameToward.position - anchor : shot.Anchor.forward;
            forward.y = 0f;
            Quaternion frame = forward.sqrMagnitude > MinSqrDistance ? Quaternion.LookRotation(forward) : Quaternion.identity;

            float eased = Mathf.SmoothStep(0f, 1f, progress);
            Vector3 position = anchor + frame * Vector3.Lerp(shot.StartOffset, shot.EndOffset, eased);
            Vector3 target = (shot.LookAt != null ? shot.LookAt.position : anchor) + Vector3.up * shot.LookHeight;
            Vector3 view = target - position;
            if (view.sqrMagnitude < MinSqrDistance) return;

            _camera.SetPositionAndRotation(position, Quaternion.LookRotation(view));
        }

        private void Block()
        {
            _blockedWasEnabled = new bool[_blocked.Length];
            for (int i = 0; i < _blocked.Length; i++)
            {
                if (_blocked[i] == null) continue;
                _blockedWasEnabled[i] = _blocked[i].enabled;
                _blocked[i].enabled = false;
            }
            SetCanvasesVisible(false);
        }

        // 원래 꺼져 있던 것(예: 결과 화면이 막아 둔 입력)은 켜지 않는다.
        private void Restore()
        {
            for (int i = 0; i < _blocked.Length; i++)
            {
                if (_blocked[i] != null && _blockedWasEnabled != null && _blockedWasEnabled[i]) _blocked[i].enabled = true;
            }
            SetCanvasesVisible(true);
            SetBars(0f);
        }

        private void SetCanvasesVisible(bool visible)
        {
            foreach (Canvas canvas in _hiddenCanvases)
            {
                if (canvas != null) canvas.enabled = visible;
            }
        }

        private void SetBars(float amount)
        {
            float size = _barSize * amount;
            if (_topBar != null)
            {
                _topBar.anchorMin = new Vector2(0f, 1f - size);
                _topBar.anchorMax = Vector2.one;
            }
            if (_bottomBar != null)
            {
                _bottomBar.anchorMin = Vector2.zero;
                _bottomBar.anchorMax = new Vector2(1f, size);
            }
        }
    }
}
