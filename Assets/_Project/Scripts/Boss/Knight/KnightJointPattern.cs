using System.Collections;
using UnityEngine;

namespace BossRaid.Boss
{
    // 협공: 늑대가 옆에서 돌진하고, 시간차를 두고 기사의 검기가 다른 각도에서 날아온다.
    // 두 예고가 겹쳐도 되는 유일한 경우라, 잠금 하나를 잡고 둘을 함께 지휘한다.
    public class KnightJointPattern : GatedPattern
    {
        private const float RightAngle = 90f;

        [SerializeField] private WolfCompanion _wolf;
        [SerializeField] private WolfChargeAttack _wolfCharge;
        [SerializeField] private KnightWavePattern _wave;
        // 늑대가 자리 잡는 곳: 플레이어 기준 기사와 직각 방향으로 이만큼 떨어진 지점.
        [SerializeField] private float _wolfDistance = 8f;
        [SerializeField] private float _wolfMoveTimeout = 1.5f;
        // 늑대가 돌진을 시작한 뒤 검기가 발사되기까지. 두 번 나눠 피할 수 있는 간격이어야 한다.
        [SerializeField] private float _waveDelay = 0.7f;

        private Coroutine _wolfRoutine;
        private bool _chargeStarted;
        private bool _wolfDone;

        public override bool IsAvailable => _wolf.CanAct;

        public override IEnumerator Execute(Transform target)
        {
            yield return Gate.Acquire(this);
            // 잠금을 기다리는 사이 늑대가 기절했을 수 있다.
            if (!_wolf.TryReserve(HandleWolfStaggered))
            {
                Gate.Release(this);
                yield break;
            }

            _chargeStarted = false;
            _wolfDone = false;
            _wolfRoutine = StartCoroutine(WolfPart(target));
            while (!_chargeStarted && !_wolfDone)
            {
                FaceFlat(target.position);
                yield return null;
            }

            if (!_wolfDone)
            {
                float wait = _wolfCharge.TelegraphTime + _waveDelay - _wave.TelegraphTime;
                if (wait > 0f) yield return new WaitForSeconds(wait);
            }

            // 늑대가 기절해도 기사의 검기는 그대로 나간다.
            yield return _wave.FireWave(target);
            while (!_wolfDone) yield return null;

            _wolf.EndReserve();
            Gate.Release(this);
        }

        protected override void Cleanup()
        {
            // 직접 시작한 코루틴은 컨트롤러가 Execute를 멈춰도 계속 돈다.
            StopWolfPart();
            _wave.Cancel();
            _wolf.EndReserve();
        }

        private IEnumerator WolfPart(Transform target)
        {
            yield return _wolf.RunTo(WolfSpot(target), _wolfMoveTimeout);
            _chargeStarted = true;
            yield return _wolfCharge.ChargeFrom(target);
            _wolfRoutine = null;
            _wolfDone = true;
        }

        private Vector3 WolfSpot(Transform target)
        {
            Vector3 toKnight = transform.position - target.position;
            toKnight.y = 0f;
            float side = Random.value < 0.5f ? RightAngle : -RightAngle;
            return target.position + Quaternion.Euler(0f, side, 0f) * toKnight.normalized * _wolfDistance;
        }

        private void HandleWolfStaggered()
        {
            StopWolfPart();
        }

        private void StopWolfPart()
        {
            if (_wolfRoutine != null) StopCoroutine(_wolfRoutine);
            _wolfRoutine = null;
            _wolfCharge.Cancel();
            _wolfDone = true;
        }
    }
}
