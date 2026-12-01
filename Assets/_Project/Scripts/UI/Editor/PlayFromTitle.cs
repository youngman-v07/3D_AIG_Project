using UnityEditor;
using UnityEditor.SceneManagement;

namespace BossRaid.UI.EditorTools
{
    // 재생 버튼은 열려 있는 씬부터 시작해서, 빌드처럼 타이틀부터 확인하려면 매번 씬을 바꿔야 했다.
    // 설정은 EditorPrefs(이 PC에만 저장)라 다른 팀원의 에디터에는 영향이 없다.
    [InitializeOnLoad]
    public static class PlayFromTitle
    {
        private const string MenuPath = "BossRaid/재생할 때 타이틀부터 시작";
        private const string PrefKey = "BossRaid.PlayFromTitle";
        private const string TitleScenePath = "Assets/_Project/Scenes/Scene_Title.unity";

        static PlayFromTitle()
        {
            // 메뉴 체크 표시는 에디터가 준비된 뒤에야 바꿀 수 있다.
            EditorApplication.delayCall += Apply;
        }

        [MenuItem(MenuPath)]
        private static void Toggle()
        {
            EditorPrefs.SetBool(PrefKey, !EditorPrefs.GetBool(PrefKey, false));
            Apply();
        }

        private static void Apply()
        {
            bool enabled = EditorPrefs.GetBool(PrefKey, false);
            EditorSceneManager.playModeStartScene = enabled
                ? AssetDatabase.LoadAssetAtPath<SceneAsset>(TitleScenePath)
                : null;
            Menu.SetChecked(MenuPath, enabled);
        }
    }
}
