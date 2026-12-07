using System;
using System.Collections.Generic;
using UnityEngine;

namespace BossRaid.UI
{
    // 스테이지별 최단 기록 1개와 최근 클리어 기록을 이 PC에 저장한다.
    public static class StageRecords
    {
        public const int RecentCapacity = 4;

        private const string KeyPrefix = "BossRaid.Records.";
        private const string DateFormat = "yyyy-MM-dd HH:mm";
        private const int MinutesToSeconds = 60;
        private const int CentisecondsPerSecond = 100;

        public readonly struct Record
        {
            public Record(float seconds, string date)
            {
                Seconds = seconds;
                Date = date;
            }

            public float Seconds { get; }
            public string Date { get; }
        }

        [Serializable]
        private class Entry
        {
            public float Seconds;
            public string Date;
        }

        [Serializable]
        private class StageData
        {
            public bool HasBest;
            public Entry Best = new Entry();
            public List<Entry> Recent = new List<Entry>();
        }

        // 치트를 쓴 판은 기록하지 않는다. 판이 시작될 때(BattleTimer) 내려 둔다.
        public static bool CheatUsed { get; set; }

        // 저장했으면 true. 치트를 쓴 판이나 이상한 값은 저장하지 않는다.
        public static bool Add(int stageIndex, float seconds)
        {
            if (CheatUsed || stageIndex < 0 || seconds <= 0f) return false;

            StageData data = Load(stageIndex);
            string date = DateTime.Now.ToString(DateFormat);
            if (!data.HasBest || seconds < data.Best.Seconds)
            {
                data.HasBest = true;
                data.Best = new Entry { Seconds = seconds, Date = date };
            }

            data.Recent.Insert(0, new Entry { Seconds = seconds, Date = date });
            if (data.Recent.Count > RecentCapacity) data.Recent.RemoveRange(RecentCapacity, data.Recent.Count - RecentCapacity);

            Save(stageIndex, data);
            return true;
        }

        public static Record? GetBest(int stageIndex)
        {
            StageData data = Load(stageIndex);
            return data.HasBest ? new Record(data.Best.Seconds, data.Best.Date) : (Record?)null;
        }

        // 가장 최근 기록이 앞에 온다.
        public static IReadOnlyList<Record> GetRecent(int stageIndex)
        {
            StageData data = Load(stageIndex);
            var result = new List<Record>(data.Recent.Count);
            foreach (Entry entry in data.Recent)
            {
                result.Add(new Record(entry.Seconds, entry.Date));
            }
            return result;
        }

        public static void ResetAll()
        {
            // 스테이지 수를 몰라도 지울 수 있도록 넉넉히 훑는다.
            const int MaxStages = 32;
            for (int i = 0; i < MaxStages; i++)
            {
                PlayerPrefs.DeleteKey(KeyPrefix + i);
            }
            PlayerPrefs.Save();
        }

        public static string FormatTime(float seconds)
        {
            int total = Mathf.FloorToInt(seconds * CentisecondsPerSecond);
            int minutes = total / (CentisecondsPerSecond * MinutesToSeconds);
            int secs = total / CentisecondsPerSecond % MinutesToSeconds;
            int centis = total % CentisecondsPerSecond;
            return $"{minutes:00}:{secs:00}.{centis:00}";
        }

        private static StageData Load(int stageIndex)
        {
            string json = PlayerPrefs.GetString(KeyPrefix + stageIndex, string.Empty);
            if (string.IsNullOrEmpty(json)) return new StageData();

            StageData data = JsonUtility.FromJson<StageData>(json);
            return data ?? new StageData();
        }

        private static void Save(int stageIndex, StageData data)
        {
            PlayerPrefs.SetString(KeyPrefix + stageIndex, JsonUtility.ToJson(data));
            PlayerPrefs.Save();
        }
    }
}
