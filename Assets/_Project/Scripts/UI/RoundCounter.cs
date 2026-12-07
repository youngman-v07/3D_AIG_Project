using BossRaid.Boss;
using TMPro;
using UnityEngine;

namespace BossRaid.UI
{
    // 황제 1페이즈(라운드) 동안만 "현재/전체"를 보여 준다.
    public class RoundCounter : MonoBehaviour
    {
        [SerializeField] private RoundDirector _roundDirector;
        [SerializeField] private EmperorPhase _phase;
        // 한글 폰트는 이 텍스트 오브젝트에 지정된 TMP 폰트 에셋을 그대로 쓴다.
        [SerializeField] private TMP_Text _label;
        [SerializeField] private string _format = "{0}/{1}";

        private void Awake()
        {
            // 첫 라운드가 시작되기 전에는 빈 글자가 아니라 아예 숨겨 둔다.
            _label.enabled = false;
        }

        private void OnEnable()
        {
            _roundDirector.OnRoundStarted += HandleRoundStarted;
            _phase.OnStageChanged += HandleStageChanged;
        }

        private void OnDisable()
        {
            _roundDirector.OnRoundStarted -= HandleRoundStarted;
            _phase.OnStageChanged -= HandleStageChanged;
        }

        private void HandleRoundStarted(int current, int total)
        {
            // 문자열은 라운드가 바뀔 때만 만든다.
            _label.text = string.Format(_format, current, total);
            _label.enabled = true;
        }

        private void HandleStageChanged(EmperorStage stage)
        {
            if (stage != EmperorStage.Rounds) _label.enabled = false;
        }
    }
}
