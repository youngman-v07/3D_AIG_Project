using System;
using System.Collections;
using TMPro;
using UnityEngine;

namespace BossRaid.UI
{
    [Serializable]
    public class StoryLine
    {
        [SerializeField] private string _speaker;
        [SerializeField, TextArea(1, 3)] private string _text;
        [SerializeField] private float _duration = 3f;

        public string Speaker => _speaker;
        public string Text => _text;
        public float Duration => _duration;
    }

    // 대사를 화면 아래 자막이나 검은 화면 나레이션으로 차례로 보여 준다. 어떤 대사를 언제 틀지는 LobbyStory·BattleStory가 정한다.
    public class StoryPlayer : MonoBehaviour
    {
        [Header("Subtitle")]
        [SerializeField] private CanvasGroup _subtitleGroup;
        [SerializeField] private TMP_Text _subtitleSpeaker;
        [SerializeField] private TMP_Text _subtitleText;

        [Header("Narration")]
        [SerializeField] private CanvasGroup _narrationGroup;
        [SerializeField] private TMP_Text _narrationText;
        // 나레이션 중에는 플레이어가 움직이면 어색해서 입력을 막는다. 없으면 막지 않는다.
        [SerializeField] private PlayerInputLock _inputLock;

        [SerializeField] private float _fadeTime = 0.35f;
        [SerializeField] private float _gapBetweenLines = 0.15f;

        private Coroutine _routine;
        private bool _lockedByNarration;

        public bool IsPlaying => _routine != null;

        private void Awake()
        {
            SetAlpha(_subtitleGroup, 0f);
            SetAlpha(_narrationGroup, 0f);
        }

        private void OnDisable()
        {
            ReleaseLock();
        }

        // 새 대사가 오면 하던 대사는 끊는다. 전투 상황이 바뀌었는데 지난 대사가 남아 있으면 어긋나 보인다.
        public void Play(StoryLine[] lines, bool narration, Action onFinished = null)
        {
            if (lines == null || lines.Length == 0)
            {
                onFinished?.Invoke();
                return;
            }

            Stop();
            _routine = StartCoroutine(PlayRoutine(lines, narration, onFinished));
        }

        public void Stop()
        {
            if (_routine != null) StopCoroutine(_routine);
            _routine = null;
            SetAlpha(_subtitleGroup, 0f);
            SetAlpha(_narrationGroup, 0f);
            ReleaseLock();
        }

        private IEnumerator PlayRoutine(StoryLine[] lines, bool narration, Action onFinished)
        {
            CanvasGroup group = narration ? _narrationGroup : _subtitleGroup;
            if (narration && _inputLock != null)
            {
                _inputLock.Lock();
                _lockedByNarration = true;
            }

            if (narration) yield return Fade(group, 0f, 1f);

            for (int i = 0; i < lines.Length; i++)
            {
                ShowLine(lines[i], narration);
                if (!narration) yield return Fade(group, 0f, 1f);
                yield return new WaitForSeconds(lines[i].Duration);
                if (!narration) yield return Fade(group, 1f, 0f);
                yield return new WaitForSeconds(_gapBetweenLines);
            }

            if (narration) yield return Fade(group, 1f, 0f);

            ReleaseLock();
            _routine = null;
            onFinished?.Invoke();
        }

        private void ShowLine(StoryLine line, bool narration)
        {
            if (narration)
            {
                _narrationText.text = line.Text;
                return;
            }

            bool hasSpeaker = !string.IsNullOrEmpty(line.Speaker);
            _subtitleSpeaker.gameObject.SetActive(hasSpeaker);
            _subtitleSpeaker.text = line.Speaker;
            _subtitleText.text = line.Text;
        }

        private IEnumerator Fade(CanvasGroup group, float from, float to)
        {
            float elapsed = 0f;
            while (elapsed < _fadeTime)
            {
                elapsed += Time.deltaTime;
                SetAlpha(group, Mathf.Lerp(from, to, elapsed / _fadeTime));
                yield return null;
            }
            SetAlpha(group, to);
        }

        private void ReleaseLock()
        {
            if (!_lockedByNarration) return;

            _lockedByNarration = false;
            if (_inputLock != null) _inputLock.Unlock();
        }

        private static void SetAlpha(CanvasGroup group, float alpha)
        {
            if (group != null) group.alpha = alpha;
        }
    }
}
