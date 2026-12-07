using BossRaid.Boss;
using BossRaid.Common;
using BossRaid.Player;
using System.Collections.Generic;
using TMPro;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.UI;

namespace BossRaid.UI.Editor
{
    // 열린 씬에 대사 UI(자막·나레이션)를 만들고, 씬 종류에 맞는 대사와 이벤트를 연결한다.
    // 씬 세 개에 같은 구성을 손으로 만들면 어긋나기 쉬워서 메뉴 하나로 만든다. 다시 누르면 기존 것을 지우고 새로 만든다.
    public static class StorySetupMenu
    {
        private const string RootName = "StoryCanvas";
        private const string FontPath = "Assets/_Project/Art/Fonts/NotoSansKR-Medium SDF.asset";
        private const int SortingOrder = 40;
        private const float SubtitleBottom = 200f;

        private static readonly Color SpeakerColor = new Color(0.95f, 0.78f, 0.45f);
        private static readonly Color NarrationBack = new Color(0f, 0f, 0f, 0.92f);

        [MenuItem("BossRaid/스토리 대사 연결 (열린 씬)")]
        private static void Setup()
        {
            GameObject old = GameObject.Find(RootName);
            if (old != null) Undo.DestroyObjectImmediate(old);

            TMP_FontAsset font = AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(FontPath);
            StoryPlayer player = BuildCanvas(font);
            GameObject root = player.gameObject;

            var lobbyPanel = Object.FindFirstObjectByType<StageSelectPanel>(FindObjectsInactive.Include);
            var knight = Object.FindFirstObjectByType<KnightPhase>(FindObjectsInactive.Include);
            var golem = Object.FindFirstObjectByType<BossPhase>(FindObjectsInactive.Include);

            string kind;
            if (knight != null) { WireKnight(root, player, knight); kind = "흑기사"; }
            else if (golem != null) { WireGolem(root, player, golem); kind = "골렘"; }
            else if (lobbyPanel != null) { WireLobby(root, player, lobbyPanel); kind = "대기실"; }
            else
            {
                Undo.DestroyObjectImmediate(root);
                EditorUtility.DisplayDialog("스토리 연결", "대기실·골렘·흑기사 씬이 아니라서 만들지 않았습니다.", "확인");
                return;
            }

            EditorSceneManager.MarkSceneDirty(root.scene);
            Selection.activeGameObject = root;
            EditorUtility.DisplayDialog("스토리 연결", kind + " 씬에 대사를 연결했습니다. 씬을 저장하세요.", "확인");
        }

        // ---------------- UI ----------------

        private static StoryPlayer BuildCanvas(TMP_FontAsset font)
        {
            var root = new GameObject(RootName, typeof(RectTransform), typeof(Canvas), typeof(CanvasScaler));
            Undo.RegisterCreatedObjectUndo(root, "Story Canvas");
            var canvas = root.GetComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.sortingOrder = SortingOrder;
            var scaler = root.GetComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1920f, 1080f);
            scaler.matchWidthOrHeight = 0.5f;

            // 자막: 화면 아래 보스 HP 바 위. 예고 범위를 가리지 않게 배경 없이 그림자만 둔다.
            var subtitle = NewRect("Subtitle", root.transform);
            subtitle.anchorMin = new Vector2(0.5f, 0f);
            subtitle.anchorMax = new Vector2(0.5f, 0f);
            subtitle.pivot = new Vector2(0.5f, 0f);
            subtitle.anchoredPosition = new Vector2(0f, SubtitleBottom);
            subtitle.sizeDelta = new Vector2(1400f, 130f);
            var subtitleGroup = subtitle.gameObject.AddComponent<CanvasGroup>();
            subtitleGroup.blocksRaycasts = false;
            subtitleGroup.interactable = false;

            TMP_Text speaker = NewText("Speaker", subtitle, font, 30f, SpeakerColor);
            Place(speaker.rectTransform, new Vector2(0f, 0.62f), new Vector2(1f, 1f));
            TMP_Text line = NewText("Line", subtitle, font, 38f, Color.white);
            Place(line.rectTransform, new Vector2(0f, 0f), new Vector2(1f, 0.62f));

            // 나레이션: 화면 전체를 어둡게 덮고 가운데에 글.
            var narration = NewRect("Narration", root.transform);
            Place(narration, Vector2.zero, Vector2.one);
            var back = narration.gameObject.AddComponent<Image>();
            back.color = NarrationBack;
            back.raycastTarget = false;
            var narrationGroup = narration.gameObject.AddComponent<CanvasGroup>();
            narrationGroup.blocksRaycasts = false;
            narrationGroup.interactable = false;
            TMP_Text narrationText = NewText("Text", narration, font, 42f, Color.white);
            Place(narrationText.rectTransform, new Vector2(0.15f, 0.2f), new Vector2(0.85f, 0.8f));
            narrationText.lineSpacing = 20f;

            var player = root.AddComponent<StoryPlayer>();
            var so = new SerializedObject(player);
            so.FindProperty("_subtitleGroup").objectReferenceValue = subtitleGroup;
            so.FindProperty("_subtitleSpeaker").objectReferenceValue = speaker;
            so.FindProperty("_subtitleText").objectReferenceValue = line;
            so.FindProperty("_narrationGroup").objectReferenceValue = narrationGroup;
            so.FindProperty("_narrationText").objectReferenceValue = narrationText;
            so.FindProperty("_inputLock").objectReferenceValue =
                Object.FindFirstObjectByType<PlayerInputLock>(FindObjectsInactive.Include);
            so.ApplyModifiedPropertiesWithoutUndo();

            subtitleGroup.alpha = 0f;
            narrationGroup.alpha = 0f;
            return player;
        }

        private static RectTransform NewRect(string name, Transform parent)
        {
            var go = new GameObject(name, typeof(RectTransform));
            go.transform.SetParent(parent, false);
            return (RectTransform)go.transform;
        }

        private static TMP_Text NewText(string name, Transform parent, TMP_FontAsset font, float size, Color color)
        {
            var rect = NewRect(name, parent);
            var text = rect.gameObject.AddComponent<TextMeshProUGUI>();
            if (font != null) text.font = font;
            text.fontSize = size;
            text.color = color;
            text.alignment = TextAlignmentOptions.Center;
            text.textWrappingMode = TextWrappingModes.Normal;
            text.raycastTarget = false;
            // 밝은 모래 바닥 위에서도 읽히도록 외곽선을 준다.
            text.outlineWidth = 0.2f;
            text.outlineColor = new Color32(0, 0, 0, 220);
            return text;
        }

        private static void Place(RectTransform rect, Vector2 min, Vector2 max)
        {
            rect.anchorMin = min;
            rect.anchorMax = max;
            rect.offsetMin = Vector2.zero;
            rect.offsetMax = Vector2.zero;
        }

        // ---------------- 연결 ----------------

        private static void WireLobby(GameObject root, StoryPlayer player, StageSelectPanel panel)
        {
            var story = root.AddComponent<LobbyStory>();
            var so = new SerializedObject(story);
            so.FindProperty("_story").objectReferenceValue = player;
            so.FindProperty("_gate").objectReferenceValue =
                new SerializedObject(panel).FindProperty("_gate").objectReferenceValue;
            SetLines(so, "_prologue",
                L("", "잿불 콜로세움.\n황제는 꺾은 자들에게 목줄을 채워 이곳에서 싸우게 한다.", 4.5f),
                L("", "목줄을 찬 자는 자신을 잊는다.\n끊는 방법은 단 하나, 쓰러지는 것뿐이다.", 4.5f),
                L("", "스승 아르델이 목줄에 묶여 끌려간 지 일 년.\n그리고 오늘, 목줄 없이 들어온 검투사가 하나 있다.", 5f),
                L("", "\"스승님. 반드시 찾아내겠습니다.\"", 3.5f));
            SetLines(so, "_onGateFirstUse",
                L("황제", "목줄도 없이 걸어 들어온 자라니. 좋다, 어디까지 가는지 보자.", 4f));
            SetLines(so, "_interlude",
                L("황제", "다음 상대를 부르지. 반역자, 흑기사 아르델.", 3.5f),
                L("주인공", "…스승님.", 2.5f));

            Transform hero = FindPlayer();
            var gate = so.FindProperty("_gate").objectReferenceValue as Component;
            if (hero != null && gate != null)
            {
                so.FindProperty("_cinematic").objectReferenceValue = BuildCinematic(root);
                Transform gateT = gate.transform;
                // 대문 쪽 높은 곳에서 주인공을 내려다보다가, 옆얼굴, 마지막엔 어깨 너머로 대문을 본다.
                SetShots(so, "_prologueShots",
                    new CinematicShot(hero, gateT, hero, new Vector3(0f, 4f, 9f), new Vector3(0f, 3f, 7f), 0.6f, 6.5f),
                    new CinematicShot(hero, gateT, hero, new Vector3(2.6f, 0.6f, 2.6f), new Vector3(1.9f, 0.5f, 1.9f), 0.9f, 6.5f),
                    new CinematicShot(hero, gateT, gateT, new Vector3(0.9f, 1f, -2.2f), new Vector3(0.7f, 0.9f, -1.6f), 3f, 5f));
            }
            so.ApplyModifiedPropertiesWithoutUndo();
        }

        private static void WireGolem(GameObject root, StoryPlayer player, BossPhase golem)
        {
            AddBattleStory(root, player, golem.GetComponent<Health>(), out SerializedObject so);
            so.FindProperty("_golemPhase").objectReferenceValue = golem;
            SetLines(so, "_onBattleStart",
                L("", "첫 번째 문의 문지기, 돌의 수문장.", 3f),
                L("", "그 몸에도 청록빛 목줄이 감겨 있다.", 3f));
            SetLines(so, "_onGolemCharge",
                L("", "목줄이 타오른다. 돌은 아파도 멈추지 못한다.", 3.5f));
            SetLines(so, "_onGolemEnrage",
                L("주인공", "붉어졌다… 목줄이 억지로 일으키고 있어.", 3.5f));
            SetLines(so, "_onBossDeath",
                L("", "목줄이 끊어지자 수정의 빛이 꺼졌다.", 3.5f),
                L("", "돌의 수문장은 오래된 잠으로 돌아갔다.", 3.5f),
                L("주인공", "구하는 방법이… 이것뿐인가.", 3.5f));
            SetLines(so, "_onDefeat",
                L("", "목줄 없는 검투사가 쓰러졌다. 황제는 하품을 했다.", 4f));
            so.ApplyModifiedPropertiesWithoutUndo();
        }

        private static void WireKnight(GameObject root, StoryPlayer player, KnightPhase knight)
        {
            AddBattleStory(root, player, knight.GetComponent<Health>(), out SerializedObject so);
            so.FindProperty("_knightPhase").objectReferenceValue = knight;
            so.FindProperty("_wolf").objectReferenceValue =
                Object.FindFirstObjectByType<WolfCompanion>(FindObjectsInactive.Include);
            SetLines(so, "_onBattleStart",
                L("주인공", "스승님! 저입니다. 마지막 제자입니다!", 3.5f),
                L("아르델", "……", 2f),
                L("", "목줄은 기억까지 잠재운다. 그 곁에는 하얀 늑대 서리가 있었다.", 4f));
            SetLines(so, "_onWolfStagger",
                L("주인공", "서리, 너도 기억하잖아… 비켜 줘.", 3f));
            SetLines(so, "_onKnightFalls",
                L("아르델", "…도망… 쳐라…", 2.8f));
            SetLines(so, "_onOrb",
                L("", "목줄은 쓰러지는 주인을 놓아주지 않았다. 그 힘이 서리에게로 흘러들었다.", 3.5f));
            SetLines(so, "_onHowl",
                L("", "하늘에 붉은 달이 떴다. 서리가 스승의 검을 문다.", 3f));
            SetLines(so, "_onPhaseTwo",
                L("주인공", "그 검은… 스승님의 검이야. 내가 되찾겠다.", 3.5f));
            SetLines(so, "_onBossDeath",
                L("", "목줄이 끊어졌다. 붉은 달이 천천히 저문다.", 3.5f),
                L("", "쓰러진 늑대 곁에서, 목줄에 갇혀 있던 스승의 목소리가 들려왔다.", 4f),
                L("아르델", "…많이 컸구나. 검을 쥐는 법은… 내가 가르친 그대로군.", 4.5f),
                L("아르델", "서리를… 부탁한… 아니, 이제 너 혼자구나.", 4f),
                L("아르델", "울지 마라. 너는 이겼다. 그러니 끝까지 가거라.", 4f));
            SetLines(so, "_epilogue",
                L("", "스승은 다시 눈을 뜨지 않았다.", 3.5f),
                L("", "처음으로, 귀빈석의 황제가 자리에서 일어섰다.", 3.5f),
                L("", "\"내 투사를 둘이나 부수었구나. 좋다.\n다음은 내가 직접 상대해 주지.\"", 4.5f),
                L("", "복수는 끝나지 않았다.\n다만 이제, 무엇을 위해 싸우는지는 분명했다.", 4.5f),
                L("", "— 잿불 황제와의 결산은 다음 이야기에서 —", 3.5f));
            Transform hero = FindPlayer();
            if (hero != null)
            {
                so.FindProperty("_cinematic").objectReferenceValue = BuildCinematic(root);
                Transform boss = knight.transform;
                // 쓰러진 늑대 가까이에서 시작해, 다른 쪽에서 한 번 더 보고, 마지막엔 높이 올라가며 투기장 전체를 담는다.
                SetShots(so, "_endingShots",
                    new CinematicShot(boss, hero, boss, new Vector3(3.5f, 1.2f, 5.5f), new Vector3(2.5f, 1f, 4.2f), 1f, 5f),
                    new CinematicShot(boss, hero, boss, new Vector3(-5f, 2.2f, 4f), new Vector3(-3.8f, 1.8f, 3.2f), 1.2f, 6f),
                    new CinematicShot(boss, hero, boss, new Vector3(0f, 3f, 7f), new Vector3(0f, 10f, 15f), 0.5f, 10f));
            }
            SetLines(so, "_onDefeat",
                L("아르델", "……", 2f),
                L("", "목줄이 빛난다. 대답은 없었다.", 3.5f));
            so.ApplyModifiedPropertiesWithoutUndo();
        }

        private static BattleStory AddBattleStory(GameObject root, StoryPlayer player, Health bossHealth, out SerializedObject so)
        {
            var story = root.AddComponent<BattleStory>();
            so = new SerializedObject(story);
            so.FindProperty("_story").objectReferenceValue = player;
            so.FindProperty("_gameManager").objectReferenceValue = Object.FindFirstObjectByType<GameManager>(FindObjectsInactive.Include);
            so.FindProperty("_bossHealth").objectReferenceValue = bossHealth;
            var intro = Object.FindFirstObjectByType<BattleIntro>(FindObjectsInactive.Include);
            so.FindProperty("_battleIntro").objectReferenceValue = intro != null ? intro.gameObject : null;
            return story;
        }

        // ---------------- 시네마틱 ----------------

        private static Transform FindPlayer()
        {
            var controller = Object.FindFirstObjectByType<PlayerController>(FindObjectsInactive.Include);
            return controller != null ? controller.transform : null;
        }

        private static StoryCinematic BuildCinematic(GameObject root)
        {
            // 띠는 자막보다 뒤에 그려야 자막이 가려지지 않는다.
            Image top = NewBar("LetterboxTop", root.transform);
            Image bottom = NewBar("LetterboxBottom", root.transform);
            top.transform.SetAsFirstSibling();
            bottom.transform.SetAsFirstSibling();

            var blocked = new List<Behaviour>();
            var inputLock = Object.FindFirstObjectByType<PlayerInputLock>(FindObjectsInactive.Include);
            if (inputLock != null)
            {
                SerializedProperty inputs = new SerializedObject(inputLock).FindProperty("_playerInputs");
                for (int i = 0; i < inputs.arraySize; i++)
                {
                    if (inputs.GetArrayElementAtIndex(i).objectReferenceValue is Behaviour b && !blocked.Contains(b)) blocked.Add(b);
                }
            }
            var follow = Object.FindFirstObjectByType<ThirdPersonCamera>(FindObjectsInactive.Include);
            if (follow != null && !blocked.Contains(follow)) blocked.Add(follow);
            var hero = Object.FindFirstObjectByType<PlayerController>(FindObjectsInactive.Include);
            if (hero != null)
            {
                foreach (Behaviour b in new Behaviour[] { hero, hero.GetComponent<PlayerCombat>(), hero.GetComponent<LockOn>(), hero.GetComponent<PlayerFlask>() })
                {
                    if (b != null && !blocked.Contains(b)) blocked.Add(b);
                }
            }

            var hidden = new List<Canvas>();
            foreach (Canvas c in Object.FindObjectsByType<Canvas>(FindObjectsInactive.Include, FindObjectsSortMode.None))
            {
                if (c.isRootCanvas && c.name.ToUpperInvariant().Contains("HUD")) hidden.Add(c);
            }

            var cinematic = root.AddComponent<StoryCinematic>();
            var so = new SerializedObject(cinematic);
            Camera cam = Camera.main != null ? Camera.main : Object.FindFirstObjectByType<Camera>();
            so.FindProperty("_camera").objectReferenceValue = cam != null ? cam.transform : null;
            SetObjects(so.FindProperty("_blocked"), blocked.ToArray());
            SetObjects(so.FindProperty("_hiddenCanvases"), hidden.ToArray());
            so.FindProperty("_topBar").objectReferenceValue = top.rectTransform;
            so.FindProperty("_bottomBar").objectReferenceValue = bottom.rectTransform;
            so.ApplyModifiedPropertiesWithoutUndo();
            return cinematic;
        }

        private static Image NewBar(string name, Transform parent)
        {
            var rect = NewRect(name, parent);
            rect.offsetMin = Vector2.zero;
            rect.offsetMax = Vector2.zero;
            var image = rect.gameObject.AddComponent<Image>();
            image.color = Color.black;
            image.raycastTarget = false;
            return image;
        }

        private static void SetObjects(SerializedProperty array, Object[] values)
        {
            array.arraySize = values.Length;
            for (int i = 0; i < values.Length; i++) array.GetArrayElementAtIndex(i).objectReferenceValue = values[i];
        }

        private static void SetShots(SerializedObject so, string property, params CinematicShot[] shots)
        {
            SerializedProperty array = so.FindProperty(property);
            array.arraySize = shots.Length;
            for (int i = 0; i < shots.Length; i++)
            {
                SerializedProperty e = array.GetArrayElementAtIndex(i);
                e.FindPropertyRelative("_anchor").objectReferenceValue = shots[i].Anchor;
                e.FindPropertyRelative("_frameToward").objectReferenceValue = shots[i].FrameToward;
                e.FindPropertyRelative("_lookAt").objectReferenceValue = shots[i].LookAt;
                e.FindPropertyRelative("_startOffset").vector3Value = shots[i].StartOffset;
                e.FindPropertyRelative("_endOffset").vector3Value = shots[i].EndOffset;
                e.FindPropertyRelative("_lookHeight").floatValue = shots[i].LookHeight;
                e.FindPropertyRelative("_duration").floatValue = shots[i].Duration;
            }
        }

        // ---------------- 대사 ----------------

        private struct Line
        {
            public string Speaker;
            public string Text;
            public float Duration;
        }

        private static Line L(string speaker, string text, float duration)
        {
            return new Line { Speaker = speaker, Text = text, Duration = duration };
        }

        private static void SetLines(SerializedObject so, string property, params Line[] lines)
        {
            SerializedProperty array = so.FindProperty(property);
            array.arraySize = lines.Length;
            for (int i = 0; i < lines.Length; i++)
            {
                SerializedProperty element = array.GetArrayElementAtIndex(i);
                element.FindPropertyRelative("_speaker").stringValue = lines[i].Speaker;
                element.FindPropertyRelative("_text").stringValue = lines[i].Text;
                element.FindPropertyRelative("_duration").floatValue = lines[i].Duration;
            }
        }
    }
}
