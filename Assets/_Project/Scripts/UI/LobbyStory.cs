using UnityEngine;

namespace BossRaid.UI
{
    // 대기실에서 프롤로그, 대문 앞 황제의 말, 새 상대가 열렸을 때의 막간 대사를 튼다.
    public class LobbyStory : MonoBehaviour
    {
        private const string InterludeShownKey = "BossRaid.Story.InterludeShown";

        [SerializeField] private StoryPlayer _story;
        [SerializeField] private Interactable _gate;
        // 이 순번의 스테이지가 처음 열린 뒤 대기실에 오면 막간 대사를 한 번 튼다.
        [SerializeField] private int _interludeStageIndex = 1;

        // 있으면 프롤로그를 검은 화면 대신 카메라 연출 위의 자막으로 보여 준다.
        [SerializeField] private StoryCinematic _cinematic;
        [SerializeField] private CinematicShot[] _prologueShots;

        [SerializeField] private StoryLine[] _prologue;
        [SerializeField] private StoryLine[] _onGateFirstUse;
        [SerializeField] private StoryLine[] _interlude;

        // 전투에서 돌아올 때마다 프롤로그를 다시 보면 지루해서, 게임을 켠 뒤 한 번만 튼다.
        private static bool s_prologueShown;
        private bool _gateLineShown;

        private void OnEnable()
        {
            if (_gate != null) _gate.OnInteracted += HandleGate;
        }

        private void OnDisable()
        {
            if (_gate != null) _gate.OnInteracted -= HandleGate;
        }

        private void Start()
        {
            if (!s_prologueShown)
            {
                s_prologueShown = true;
                PlayPrologue();
                return;
            }

            bool interludeShown = PlayerPrefs.GetInt(InterludeShownKey, 0) == 1;
            if (interludeShown || !StageProgress.IsUnlocked(_interludeStageIndex)) return;

            PlayerPrefs.SetInt(InterludeShownKey, 1);
            PlayerPrefs.Save();
            _story.Play(_interlude, false);
        }

        private void PlayPrologue()
        {
            if (_cinematic == null || _prologueShots == null || _prologueShots.Length == 0)
            {
                _story.Play(_prologue, true);
                return;
            }

            _cinematic.Play(_prologueShots);
            _story.Play(_prologue, false, _cinematic.End);
        }

        private void HandleGate()
        {
            if (_gateLineShown) return;

            _gateLineShown = true;
            _story.Play(_onGateFirstUse, false);
        }
    }
}
