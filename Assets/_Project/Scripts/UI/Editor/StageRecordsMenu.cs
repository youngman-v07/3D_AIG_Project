using UnityEditor;

namespace BossRaid.UI.EditorTools
{
    // 기록 화면을 확인하거나 깨끗한 상태로 되돌릴 때 쓴다.
    public static class StageRecordsMenu
    {
        private const int SampleStageCount = 3;
        private const float SampleBaseSeconds = 95f;
        private const float SampleStep = 7.31f;

        [MenuItem("BossRaid/기록 초기화")]
        private static void ResetRecords()
        {
            StageRecords.ResetAll();
        }

        [MenuItem("BossRaid/기록 샘플 채우기")]
        private static void FillSamples()
        {
            StageRecords.ResetAll();
            StageRecords.CheatUsed = false;
            for (int stage = 0; stage < SampleStageCount; stage++)
            {
                for (int i = 0; i < StageRecords.RecentCapacity + 1; i++)
                {
                    StageRecords.Add(stage, SampleBaseSeconds * (stage + 1) + SampleStep * (i % 3) + i);
                }
            }
        }
    }
}
