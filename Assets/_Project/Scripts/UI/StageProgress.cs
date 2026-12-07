using UnityEngine;

namespace BossRaid.UI
{
    // 어디까지 해금했는지를 이 PC에 저장한다.
    public static class StageProgress
    {
        private const string Key = "BossRaid.HighestUnlockedStage";

        // 저장값이 없거나 이상해도 첫 스테이지(0)는 항상 열려 있다.
        public static bool IsUnlocked(int index)
        {
            return index >= 0 && index <= Mathf.Max(0, PlayerPrefs.GetInt(Key, 0));
        }

        // 앞 스테이지를 다시 이겨도 이미 연 뒤 스테이지가 잠기지 않게 낮추지 않는다.
        public static void Unlock(int index)
        {
            if (index <= PlayerPrefs.GetInt(Key, 0)) return;

            Save(index);
        }

        public static void Reset()
        {
            Save(0);
        }

        public static void UnlockAll()
        {
            Save(int.MaxValue);
        }

        private static void Save(int index)
        {
            PlayerPrefs.SetInt(Key, index);
            PlayerPrefs.Save();
        }
    }
}
