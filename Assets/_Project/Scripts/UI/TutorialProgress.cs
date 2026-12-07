using UnityEngine;

namespace BossRaid.UI
{
    // 튜토리얼을 마쳤는지를 이 PC에 저장한다.
    public static class TutorialProgress
    {
        private const string Key = "BossRaid.TutorialDone";

        public static bool IsDone => PlayerPrefs.GetInt(Key, 0) != 0;

        public static void MarkDone()
        {
            Save(1);
        }

        public static void Reset()
        {
            Save(0);
        }

        private static void Save(int value)
        {
            PlayerPrefs.SetInt(Key, value);
            PlayerPrefs.Save();
        }
    }
}
