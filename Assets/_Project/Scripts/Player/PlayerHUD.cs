using UnityEngine;
using BossRaid.Common;

namespace BossRaid.Player
{

/// <summary>간단한 플레이어 체력바 (OnGUI). 나중에 UGUI로 교체 가능.</summary>
public class PlayerHUD : MonoBehaviour
{
    [SerializeField] Health health;
    // UI/PlayerStatusBar(UGUI)가 HP·스태미나를 그리는 씬에서는 꺼서 두 번 그려지지 않게 한다. 차지 게이지·DEFEAT는 그대로.
    [SerializeField] bool drawStatusBars = true;
    float flash;

    void Awake()
    {
        if (health == null) health = GetComponent<Health>();
        combat = GetComponent<PlayerCombat>();
        stamina = GetComponent<PlayerStamina>();
    }

    PlayerStamina stamina;

    PlayerCombat combat;

    void OnEnable() { if (health != null) health.OnDamaged += OnDamaged; }
    void OnDisable() { if (health != null) health.OnDamaged -= OnDamaged; }
    void OnDamaged(int _, Vector3 __) => flash = 0.35f;

    void OnGUI()
    {
        if (health == null) return;
        flash = Mathf.Max(0f, flash - Time.unscaledDeltaTime);

        if (drawStatusBars)
        {
        var bg = new Rect(30, 30, 320, 24);
        GUI.color = new Color(0f, 0f, 0f, 0.6f);
        GUI.DrawTexture(bg, Texture2D.whiteTexture);

        GUI.color = flash > 0f ? Color.white : new Color(0.85f, 0.15f, 0.15f);
        GUI.DrawTexture(new Rect(bg.x + 2, bg.y + 2, (bg.width - 4) * (health.Current / (float)health.Max), bg.height - 4), Texture2D.whiteTexture);

        GUI.color = Color.white;
        GUI.Label(new Rect(bg.x, bg.y + 28, 320, 24), $"HP {Mathf.CeilToInt(health.Current)} / {Mathf.CeilToInt(health.Max)}");
        }

        if (drawStatusBars && stamina != null)
        {
            var sb = new Rect(30, 90, 260, 12);
            GUI.color = new Color(0f, 0f, 0f, 0.6f);
            GUI.DrawTexture(sb, Texture2D.whiteTexture);
            GUI.color = stamina.IsExhausted ? new Color(0.8f, 0.4f, 0.2f) : new Color(0.3f, 0.8f, 0.3f);
            GUI.DrawTexture(new Rect(sb.x + 2, sb.y + 2, (sb.width - 4) * stamina.Normalized, sb.height - 4), Texture2D.whiteTexture);
            GUI.color = Color.white;
        }

        if (combat != null && combat.IsCharging)
        {
            float c = combat.ChargeNormalized;
            var r = new Rect(Screen.width * 0.5f - 100, Screen.height * 0.5f + 120, 200, 12);
            GUI.color = new Color(0f, 0f, 0f, 0.6f);
            GUI.DrawTexture(r, Texture2D.whiteTexture);
            GUI.color = c >= 1f ? new Color(1f, 0.5f, 0.1f) : new Color(1f, 0.9f, 0.4f);
            GUI.DrawTexture(new Rect(r.x + 2, r.y + 2, (r.width - 4) * c, r.height - 4), Texture2D.whiteTexture);
            GUI.color = Color.white;
        }

        if (health.IsDead)
        {
            var style = new GUIStyle(GUI.skin.label) { fontSize = 48, alignment = TextAnchor.MiddleCenter };
            GUI.Label(new Rect(0, 0, Screen.width, Screen.height), "DEFEAT", style);
        }
    }
}
}
