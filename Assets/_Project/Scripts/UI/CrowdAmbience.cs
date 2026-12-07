using System.Collections;
using BossRaid.Boss;
using BossRaid.Common;
using UnityEngine;

namespace BossRaid.UI
{
    // 관중의 소리와 횃불만 맡는다. 언제 부를지는 컷신·패턴 쪽이 정하고, 여기서는 소리 에셋이 없어도 호출 자리가 막히지 않게 둔다.
    public class CrowdAmbience : MonoBehaviour
    {
        // 비워 두면 소리 없이 호출만 받는다.
        [SerializeField] private AudioSource _source;
        [SerializeField] private AudioClip _cheerClip;
        [SerializeField] private AudioClip _murmurClip;
        [SerializeField] private Light[] _torches;
        // 횃불을 하나씩 켜고 끄는 데 드는 전체 시간.
        [SerializeField, Min(0f)] private float _oneByOneTime = 1f;

        [Header("자동 연결 (비워 두면 씬 UnityEvent로 직접 부른다)")]
        [SerializeField] private EmperorPhase _phase;
        [SerializeField] private Health _emperorHealth;
        // 빈틈을 칠 때마다 웅성임이 겹쳐 울리지 않게 하는 간격.
        [SerializeField, Min(0f)] private float _murmurCooldown = 1.5f;

        private Coroutine _torchRoutine;
        private float _nextMurmurTime;
        private bool _silenced;

        private void OnEnable()
        {
            if (_phase != null) _phase.OnBalconyJudgment += HandleJudgment;
            if (_emperorHealth != null) _emperorHealth.OnDamaged += HandleDamaged;
        }

        private void OnDisable()
        {
            if (_phase != null) _phase.OnBalconyJudgment -= HandleJudgment;
            if (_emperorHealth != null) _emperorHealth.OnDamaged -= HandleDamaged;
            _torchRoutine = null;
        }

        public void Cheer()
        {
            _silenced = false;
            Play(_cheerClip);
        }

        public void Murmur()
        {
            _silenced = false;
            Play(_murmurClip);
        }

        public void Silence()
        {
            _silenced = true;
            if (_source != null) _source.Stop();
        }

        public void SetTorches(bool lit, bool oneByOne)
        {
            if (_torchRoutine != null) StopCoroutine(_torchRoutine);
            _torchRoutine = null;

            if (oneByOne && isActiveAndEnabled) _torchRoutine = StartCoroutine(ToggleOneByOne(lit));
            else SetAll(lit);
        }

        private IEnumerator ToggleOneByOne(bool lit)
        {
            float gap = _torches.Length > 0 ? _oneByOneTime / _torches.Length : 0f;
            foreach (Light torch in _torches)
            {
                if (torch != null) torch.enabled = lit;
                if (gap > 0f) yield return new WaitForSeconds(gap);
            }
            _torchRoutine = null;
        }

        private void SetAll(bool lit)
        {
            foreach (Light torch in _torches)
            {
                if (torch != null) torch.enabled = lit;
            }
        }

        private void Play(AudioClip clip)
        {
            if (_source == null || clip == null) return;

            _source.clip = clip;
            _source.Play();
        }

        private void HandleJudgment(int index)
        {
            Cheer();
        }

        // 그로기 같은 정적 중에는 맞아도 웅성이지 않는다.
        private void HandleDamaged(int amount, Vector3 hitPoint)
        {
            if (_silenced || Time.time < _nextMurmurTime) return;

            _nextMurmurTime = Time.time + _murmurCooldown;
            Murmur();
        }
    }
}
