using System;
using UnityEngine;

namespace BossRaid.UI
{
    public enum TutorialAction { Move, LockOn, Attack, Dodge, DrinkFlask }

    [Serializable]
    public class TutorialStep
    {
        [SerializeField] private string _instruction;
        [SerializeField] private TutorialAction _action;
        // 이동 단계는 횟수 대신 TutorialDirector의 누적 시간으로 판정하므로 무시된다.
        [SerializeField] private int _requiredCount = 1;

        // 락온할 대상이 없거나 물약이 0개여서 영영 못 끝내는 경우를 건너뛰기 위한 시간. 0이면 무제한.
        [SerializeField] private float _timeoutSeconds = 30f;

        public float TimeoutSeconds => _timeoutSeconds;
        public string Instruction => _instruction;
        public TutorialAction Action => _action;
        public int RequiredCount => Mathf.Max(1, _requiredCount);
    }
}
