using TMPro;
using UnityEngine;
using UnityEngine.Events;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

namespace BossRaid.UI
{
    // 대기실 대문에서 상대를 고르는 창. 패널을 끄면 이 컴포넌트까지 꺼지지 않도록 패널의 부모에 붙인다.
    public class StageSelectPanel : MonoBehaviour
    {
        [SerializeField] private StageCatalog _catalog;
        [SerializeField] private Interactable _gate;
        [SerializeField] private PlayerInputLock _inputLock;
        [SerializeField] private ScreenFade _fade;
        [SerializeField] private GameObject _panel;
        // 카탈로그 순서대로 넣는다. 남는 버튼은 숨긴다.
        [SerializeField] private Button[] _stageButtons;
        [SerializeField] private TMP_Text[] _stageLabels;
        [SerializeField] private string _lockedSuffix = " (잠김)";
        [SerializeField] private Key _closeKey = Key.Escape;

        private UnityAction[] _clickHandlers;
        private int _closedFrame = -1;

        // 창을 닫은 ESC를 같은 프레임에 일시정지가 다시 읽지 않도록, 닫은 프레임까지 막는다.
        public bool BlocksPause => _panel.activeSelf || Time.frameCount == _closedFrame;

        private void Awake()
        {
            _panel.SetActive(false);
            _clickHandlers = new UnityAction[_stageButtons.Length];
            for (int i = 0; i < _stageButtons.Length; i++)
            {
                int index = i;
                _clickHandlers[i] = () => Select(index);
                _stageButtons[i].onClick.AddListener(_clickHandlers[i]);
            }
        }

        private void OnDestroy()
        {
            for (int i = 0; i < _stageButtons.Length; i++)
            {
                if (_stageButtons[i] != null) _stageButtons[i].onClick.RemoveListener(_clickHandlers[i]);
            }
        }

        private void OnEnable()
        {
            _gate.OnInteracted += Open;
        }

        private void OnDisable()
        {
            _gate.OnInteracted -= Open;
        }

        private void Update()
        {
            if (!_panel.activeSelf || _fade.IsBusy) return;

            Keyboard keyboard = Keyboard.current;
            if (keyboard != null && keyboard[_closeKey].wasPressedThisFrame) Close();
        }

        public void Select(int index)
        {
            if (_fade.IsBusy || index >= _catalog.Count || !StageProgress.IsUnlocked(index)) return;

            string sceneName = _catalog.SceneName(index);
            _fade.FadeOutThen(() =>
            {
                Time.timeScale = 1f;
                SceneManager.LoadScene(sceneName);
            });
        }

        public void Close()
        {
            if (!_panel.activeSelf || _fade.IsBusy) return;

            _panel.SetActive(false);
            _closedFrame = Time.frameCount;
            _gate.SetAvailable(true);
            _inputLock.Unlock();
        }

        private void Open()
        {
            Refresh();
            _gate.SetAvailable(false);
            _inputLock.Lock();
            _panel.SetActive(true);
        }

        // 해금 상태는 창을 열 때마다 다시 읽는다.
        private void Refresh()
        {
            for (int i = 0; i < _stageButtons.Length; i++)
            {
                bool exists = i < _catalog.Count;
                _stageButtons[i].gameObject.SetActive(exists);
                if (!exists) continue;

                bool unlocked = StageProgress.IsUnlocked(i);
                _stageButtons[i].interactable = unlocked;
                _stageLabels[i].text = unlocked ? _catalog.DisplayName(i) : string.Concat(_catalog.DisplayName(i), _lockedSuffix);
            }
        }
    }
}
