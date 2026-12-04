using UnityEditor;

namespace BossRaid.UI.EditorTools
{
    // 해금 흐름을 처음부터 다시 확인하거나, 앞 스테이지를 건너뛰고 확인할 때 쓴다.
    public static class StageProgressMenu
    {
        [MenuItem("BossRaid/해금 초기화")]
        private static void ResetProgress()
        {
            StageProgress.Reset();
        }

        [MenuItem("BossRaid/모두 해금")]
        private static void UnlockAll()
        {
            StageProgress.UnlockAll();
        }
    }
}
