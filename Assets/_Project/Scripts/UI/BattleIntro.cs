using System.Collections;
using UnityEngine;

namespace BossRaid.UI
{
    // 전투 씬을 불러올 때마다(게임 시작, 재시작) 눈을 깜빡이며 깨어나는 연출을 보여 주고, 그동안 전투를 막아 둔다.
    public class BattleIntro : MonoBehaviour
    {
        // 플레이어 이동·공격, 보스 AI, 일시정지. 카메라는 끄면 연출이 끝날 때 플레이어 뒤로 튀므로 넣지 않는다.
        [SerializeField] private Behaviour[] _blockedDuringIntro;
        [SerializeField] private RectTransform _topLid;
        [SerializeField] private RectTransform _bottomLid;
        [SerializeField] private CanvasGroup _banner;
        // 눈꺼풀 곡선이 가운데에서 내려오는 깊이(화면 높이 비율). 스프라이트의 곡선 깊이와 맞춰야 한다.
        [SerializeField] private float _curveDepth = 0.12f;
        // 감았을 때 가운데가 딱 맞닿기만 하면 경계선이 1픽셀 비쳐서 조금 더 겹친다.
        [SerializeField] private float _closedOverlap = 0.01f;
        // 0 = 감음, 1 = 완전히 뜸. 마지막 키의 시간이 연출 길이다.
        [SerializeField] private AnimationCurve _eyeOpen = new AnimationCurve(
            new Keyframe(0f, 0f), new Keyframe(0.8f, 0f), new Keyframe(1.3f, 0.25f), new Keyframe(1.6f, 0f),
            new Keyframe(1.8f, 0f), new Keyframe(2.4f, 0.55f), new Keyframe(2.65f, 0.05f), new Keyframe(2.8f, 0.05f),
            new Keyframe(3.8f, 1f), new Keyframe(5f, 1f));
        [SerializeField] private AnimationCurve _bannerAlpha = new AnimationCurve(
            new Keyframe(0f, 0f), new Keyframe(3.4f, 0f), new Keyframe(4f, 1f), new Keyframe(4.6f, 1f), new Keyframe(5f, 0f));

        public bool IsFinished { get; private set; }

        private void Awake()
        {
            SetBlocked(true);
            ApplyFrame(0f);
        }

        private void Start()
        {
            StartCoroutine(Play());
        }

        private IEnumerator Play()
        {
            float duration = _eyeOpen.keys[_eyeOpen.length - 1].time;
            float time = 0f;
            while (time < duration)
            {
                ApplyFrame(time);
                yield return null;
                time += Time.unscaledDeltaTime;
            }

            ApplyFrame(duration);
            SetBlocked(false);
            IsFinished = true;
            gameObject.SetActive(false);
        }

        private void ApplyFrame(float time)
        {
            // 눈꺼풀 모양은 그대로 두고 위치만 옮긴다. 높이를 늘리고 줄이면 곡선도 같이 늘어나 감았을 때 양 끝에 틈이 생긴다.
            // 감았을 때 곡선 가운데가 화면 가운데에서 만나고, 양 끝은 곡선 깊이만큼 겹친다.
            float closedEdge = _curveDepth + _closedOverlap;
            float lidSize = 0.5f + closedEdge;
            float shift = Mathf.Clamp01(_eyeOpen.Evaluate(time)) * lidSize;
            float topBottomEdge = 0.5f - closedEdge + shift;
            _topLid.anchorMin = new Vector2(_topLid.anchorMin.x, topBottomEdge);
            _topLid.anchorMax = new Vector2(_topLid.anchorMax.x, topBottomEdge + lidSize);
            float bottomTopEdge = 0.5f + closedEdge - shift;
            _bottomLid.anchorMin = new Vector2(_bottomLid.anchorMin.x, bottomTopEdge - lidSize);
            _bottomLid.anchorMax = new Vector2(_bottomLid.anchorMax.x, bottomTopEdge);
            _banner.alpha = Mathf.Clamp01(_bannerAlpha.Evaluate(time));
        }

        private void SetBlocked(bool blocked)
        {
            foreach (Behaviour behaviour in _blockedDuringIntro)
            {
                behaviour.enabled = !blocked;
            }
        }
    }
}
