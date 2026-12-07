using BossRaid.Boss;
using BossRaid.Common;
using UnityEngine;
using UnityEngine.UI;

namespace BossRaid.UI
{
    public class BossHealthBar : MonoBehaviour
    {
        private const float TwoPi = Mathf.PI * 2f;

        [SerializeField] private Health _bossHealth;
        [SerializeField] private ResourceBar _bar;
        // 소환 페이즈가 없는 보스에도 쓸 수 있도록 비어 있으면 특수 상태를 쓰지 않는다.
        [SerializeField] private BossPhase _bossPhase;
        [SerializeField] private Color _normalFillColor = new Color(0.8f, 0.12f, 0.1f);
        [SerializeField] private Image _frame;
        // 남은 미니언 수를 보여 주는 점. 소환 목록 길이만큼 넣는다.
        [SerializeField] private Image[] _minionDots;
        // 보호막 중에는 HP가 줄지 않으므로, 채움 색을 바꿔 "지금은 때려도 소용없다"를 알린다.
        [SerializeField] private Color _shieldFillColor = new Color(0.25f, 0.85f, 0.95f);
        [SerializeField] private Color _shieldFrameColor = new Color(0.2f, 0.8f, 1f, 0.9f);
        [SerializeField] private float _framePulseRate = 1.5f;
        [SerializeField] private Color _minionAliveColor = new Color(0.35f, 0.95f, 1f);
        [SerializeField] private Color _minionDeadColor = new Color(0.15f, 0.15f, 0.15f, 0.8f);
        // 페이즈에 따라 다른 몸으로 바뀌는 보스만 연결한다. 비어 있으면 이름과 색이 그대로다.
        [SerializeField] private KnightPhase _knightPhase;
        [SerializeField] private Text _nameLabel;
        [SerializeField] private string _phaseTwoName = "검은 늑대";
        [SerializeField] private Color _phaseTwoFillColor = new Color(0.55f, 0.03f, 0.1f);

        private Color _normalFrameColor;
        private bool _shielded;

        private void Awake()
        {
            if (_frame != null) _normalFrameColor = _frame.color;
            SetDotsVisible(0);
        }

        private void OnEnable()
        {
            _bossHealth.OnDamaged += HandleDamaged;
            if (_knightPhase != null) _knightPhase.OnPhaseTwoStarted += HandlePhaseTwoStarted;
            if (_bossPhase == null) return;
            _bossPhase.OnShieldStarted += HandleShieldStarted;
            _bossPhase.OnShieldEnded += HandleShieldEnded;
            _bossPhase.OnMinionCountChanged += HandleMinionCountChanged;
        }

        private void OnDisable()
        {
            _bossHealth.OnDamaged -= HandleDamaged;
            if (_knightPhase != null) _knightPhase.OnPhaseTwoStarted -= HandlePhaseTwoStarted;
            if (_bossPhase == null) return;
            _bossPhase.OnShieldStarted -= HandleShieldStarted;
            _bossPhase.OnShieldEnded -= HandleShieldEnded;
            _bossPhase.OnMinionCountChanged -= HandleMinionCountChanged;
        }

        // Health는 Awake에서 현재 HP를 채우므로, 모든 Awake가 끝난 Start에서 처음 값을 그린다.
        private void Start()
        {
            _bar.SetBaseColor(_normalFillColor);
            Refresh();
        }

        // 테두리 맥동은 데이터가 아니라 연출이라 이벤트로 받을 값이 없어서, 보호막 중에만 매 프레임 그린다.
        private void Update()
        {
            if (!_shielded || _frame == null) return;

            float t = 0.5f + 0.5f * Mathf.Sin(Time.time * _framePulseRate * TwoPi);
            _frame.color = Color.Lerp(_normalFrameColor, _shieldFrameColor, t);
        }

        private void HandleDamaged(int amount, Vector3 hitPoint)
        {
            Refresh();
        }

        private void HandlePhaseTwoStarted()
        {
            _normalFillColor = _phaseTwoFillColor;
            _bar.SetBaseColor(_normalFillColor);
            if (_nameLabel != null) _nameLabel.text = _phaseTwoName;
        }

        private void HandleShieldStarted()
        {
            _shielded = true;
            _bar.SetBaseColor(_shieldFillColor);
        }

        private void HandleShieldEnded()
        {
            _shielded = false;
            _bar.SetBaseColor(_normalFillColor);
            if (_frame != null) _frame.color = _normalFrameColor;
            SetDotsVisible(0);
        }

        private void HandleMinionCountChanged(int alive, int total)
        {
            SetDotsVisible(total);
            for (int i = 0; i < total && i < _minionDots.Length; i++)
            {
                _minionDots[i].color = i < alive ? _minionAliveColor : _minionDeadColor;
            }
        }

        private void SetDotsVisible(int count)
        {
            if (_minionDots == null) return;
            for (int i = 0; i < _minionDots.Length; i++) _minionDots[i].gameObject.SetActive(i < count);
        }

        private void Refresh()
        {
            _bar.SetRatio((float)_bossHealth.Current / _bossHealth.Max);
        }
    }
}
