using System;
using TMPro;
using UnityEngine;
using UnityEngine.InputSystem;

namespace BossRaid.UI
{
    // 타이틀의 기록 창. 열릴 때마다(OnEnable) 저장된 값을 다시 읽어 보여 준다.
    public class RecordsPanel : MonoBehaviour
    {
        [Serializable]
        private class StageColumn
        {
            [SerializeField] private GameObject _root;
            [SerializeField] private TMP_Text _stageName;
            // 0번 줄이 최단 기록, 그 뒤는 최근 기록(최신순)이다.
            [SerializeField] private TMP_Text[] _times;
            [SerializeField] private TMP_Text[] _dates;

            public GameObject Root => _root;
            public TMP_Text StageName => _stageName;
            public TMP_Text[] Times => _times;
            public TMP_Text[] Dates => _dates;
        }

        [SerializeField] private StageCatalog _catalog;
        [SerializeField] private StageColumn[] _columns;
        [SerializeField] private string _emptyText = "-";
        [SerializeField] private Key _closeKey = Key.Escape;

        private void OnEnable()
        {
            Refresh();
        }

        private void Update()
        {
            Keyboard keyboard = Keyboard.current;
            if (keyboard != null && keyboard[_closeKey].wasPressedThisFrame) gameObject.SetActive(false);
        }

        private void Refresh()
        {
            for (int i = 0; i < _columns.Length; i++)
            {
                StageColumn column = _columns[i];
                bool exists = i < _catalog.Count;
                column.Root.SetActive(exists);
                if (!exists) continue;

                column.StageName.text = _catalog.DisplayName(i);
                StageRecords.Record? best = StageRecords.GetBest(i);
                ShowRow(column, 0, best);

                var recent = StageRecords.GetRecent(i);
                for (int row = 1; row < column.Times.Length; row++)
                {
                    int recentIndex = row - 1;
                    ShowRow(column, row, recentIndex < recent.Count ? recent[recentIndex] : (StageRecords.Record?)null);
                }
            }
        }

        private void ShowRow(StageColumn column, int row, StageRecords.Record? record)
        {
            column.Times[row].text = record.HasValue ? StageRecords.FormatTime(record.Value.Seconds) : _emptyText;
            column.Dates[row].text = record.HasValue ? record.Value.Date : string.Empty;
        }
    }
}
