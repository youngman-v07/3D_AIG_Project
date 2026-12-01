using System.Collections.Generic;
using TMPro;
using UnityEngine;

namespace BossRaid.UI
{
    public class OptionsMenu : MonoBehaviour
    {
        private const string ScreenModeKey = "Options.ScreenMode";
        private const string ResolutionWidthKey = "Options.ResolutionWidth";
        private const string ResolutionHeightKey = "Options.ResolutionHeight";
        private const string QualityKey = "Options.Quality";

        [SerializeField] private TMP_Dropdown _screenModeDropdown;
        [SerializeField] private TMP_Dropdown _resolutionDropdown;
        [SerializeField] private TMP_Dropdown _qualityDropdown;
        [SerializeField] private string[] _screenModeLabels = { "전체 화면", "창 모드" };
        // 프로젝트 품질 단계 이름(Mobile, PC)은 PC 게임에서 어색해서, 같은 순서로 보여 줄 이름만 바꾼다.
        [SerializeField] private string[] _qualityLabels = { "낮음", "높음" };

        private static readonly FullScreenMode[] ScreenModes = { FullScreenMode.FullScreenWindow, FullScreenMode.Windowed };

        private readonly List<Vector2Int> _resolutions = new List<Vector2Int>();

        // 옵션 창은 꺼진 채 시작해 Awake가 늦게 불리므로, 저장된 설정은 창과 상관없이 실행할 때 한 번만 적용한다.
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        private static void ApplySavedSettings()
        {
            if (PlayerPrefs.HasKey(QualityKey))
            {
                int quality = Mathf.Clamp(PlayerPrefs.GetInt(QualityKey), 0, QualitySettings.names.Length - 1);
                QualitySettings.SetQualityLevel(quality, true);
            }

            FullScreenMode mode = Screen.fullScreenMode;
            if (PlayerPrefs.HasKey(ScreenModeKey))
            {
                mode = ScreenModes[Mathf.Clamp(PlayerPrefs.GetInt(ScreenModeKey), 0, ScreenModes.Length - 1)];
            }

            if (PlayerPrefs.HasKey(ResolutionWidthKey) && PlayerPrefs.HasKey(ResolutionHeightKey))
            {
                Screen.SetResolution(PlayerPrefs.GetInt(ResolutionWidthKey), PlayerPrefs.GetInt(ResolutionHeightKey), mode);
            }
            else
            {
                Screen.fullScreenMode = mode;
            }
        }

        private void Awake()
        {
            BuildResolutionList();
            FillDropdowns();
            ShowCurrentValues();
        }

        public void SetScreenMode(int index)
        {
            Screen.fullScreenMode = ScreenModes[index];
            PlayerPrefs.SetInt(ScreenModeKey, index);
            PlayerPrefs.Save();
        }

        public void SetResolution(int index)
        {
            Vector2Int size = _resolutions[index];
            Screen.SetResolution(size.x, size.y, Screen.fullScreenMode);
            PlayerPrefs.SetInt(ResolutionWidthKey, size.x);
            PlayerPrefs.SetInt(ResolutionHeightKey, size.y);
            PlayerPrefs.Save();
        }

        public void SetQuality(int index)
        {
            QualitySettings.SetQualityLevel(index, true);
            PlayerPrefs.SetInt(QualityKey, index);
            PlayerPrefs.Save();
        }

        // 모니터가 같은 크기를 주사율별로 여러 번 알려 주므로, 크기가 같은 것은 하나만 남긴다.
        private void BuildResolutionList()
        {
            _resolutions.Clear();
            foreach (Resolution resolution in Screen.resolutions)
            {
                Vector2Int size = new Vector2Int(resolution.width, resolution.height);
                if (!_resolutions.Contains(size)) _resolutions.Add(size);
            }

            Vector2Int current = new Vector2Int(Screen.width, Screen.height);
            if (!_resolutions.Contains(current)) _resolutions.Add(current);
        }

        private void FillDropdowns()
        {
            _screenModeDropdown.ClearOptions();
            _screenModeDropdown.AddOptions(new List<string>(_screenModeLabels));

            List<string> resolutionLabels = new List<string>();
            foreach (Vector2Int size in _resolutions)
            {
                resolutionLabels.Add($"{size.x} × {size.y}");
            }
            _resolutionDropdown.ClearOptions();
            _resolutionDropdown.AddOptions(resolutionLabels);

            int qualityCount = Mathf.Min(_qualityLabels.Length, QualitySettings.names.Length);
            List<string> qualityLabels = new List<string>();
            for (int i = 0; i < qualityCount; i++)
            {
                qualityLabels.Add(_qualityLabels[i]);
            }
            _qualityDropdown.ClearOptions();
            _qualityDropdown.AddOptions(qualityLabels);
        }

        // 드롭다운 이벤트로 값을 다시 적용·저장하지 않도록 알림 없이 표시만 맞춘다.
        private void ShowCurrentValues()
        {
            int screenMode = Screen.fullScreenMode == FullScreenMode.Windowed ? 1 : 0;
            int resolution = _resolutions.IndexOf(new Vector2Int(Screen.width, Screen.height));
            int quality = Mathf.Clamp(QualitySettings.GetQualityLevel(), 0, _qualityDropdown.options.Count - 1);

            _screenModeDropdown.SetValueWithoutNotify(screenMode);
            _resolutionDropdown.SetValueWithoutNotify(resolution);
            _qualityDropdown.SetValueWithoutNotify(quality);
        }
    }
}
