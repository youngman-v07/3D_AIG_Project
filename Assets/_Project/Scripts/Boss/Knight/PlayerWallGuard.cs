using UnityEngine;

namespace BossRaid.Boss
{
    // 에이전트로 움직이는 보스 몸이 플레이어를 벽에 밀어붙이면, 겹침 해소가 얇은 벽 콜라이더 너머로 밀어낸다.
    // 벽이나 바닥을 가로지른 이동은 직전의 안쪽 위치로 되돌린다.
    public class PlayerWallGuard : MonoBehaviour
    {
        [SerializeField] private CharacterController _player;
        [SerializeField] private LayerMask _wallMask;
        // 한 프레임에 이보다 멀리 옮긴 것은 의도한 순간이동으로 본다.
        [SerializeField] private float _maxStep = 3f;

        private Vector3 _lastInside;

        private void Start()
        {
            _lastInside = _player.transform.position;
        }

        // 플레이어와 보스가 모두 움직인 뒤, 그려지기 전에 확인한다.
        private void LateUpdate()
        {
            Vector3 position = _player.transform.position;
            bool crossed = (position - _lastInside).sqrMagnitude <= _maxStep * _maxStep
                && Physics.Linecast(_lastInside, position, _wallMask, QueryTriggerInteraction.Ignore);
            if (!crossed)
            {
                _lastInside = position;
                return;
            }

            // CharacterController가 켜져 있으면 위치를 직접 바꿔도 되돌아간다.
            bool wasEnabled = _player.enabled;
            _player.enabled = false;
            _player.transform.position = _lastInside;
            _player.enabled = wasEnabled;
        }
    }
}
