using System;
using System.Collections;
using BossRaid.Common;
using UnityEngine;

namespace BossRaid.UI
{
    // 승리하면 아레나의 문을 연다: 철창이 바닥 아래로 내려가고, 이어서 문짝이 아레나 안쪽으로 열린다.
    public class StageGates : MonoBehaviour
    {
        [Serializable]
        private class Gate
        {
            // 원점이 경첩에 있는 문짝.
            [SerializeField] private Transform _doorLeft;
            [SerializeField] private Transform _doorRight;
            [SerializeField] private Transform _portcullis;
            // 문 뒤 면. 열리면 빛나는 머티리얼로 바꾼다.
            [SerializeField] private Renderer _back;

            public Transform DoorLeft => _doorLeft;
            public Transform DoorRight => _doorRight;
            public Transform Portcullis => _portcullis;
            public Renderer Back => _back;
        }

        [SerializeField] private GameManager _gameManager;
        [SerializeField] private Gate[] _gates;
        [SerializeField] private Material _openBackMaterial;
        [SerializeField] private float _openDelay = 0.5f;

        [Header("철창")]
        // 문 위에는 철창이 숨을 공간이 없어 바닥 속으로 내린다. 철창 높이(약 10.95m)보다 커야 다 가려진다.
        [SerializeField] private float _portcullisDrop = 11.1f;
        [SerializeField] private float _portcullisTime = 2.4f;
        // 사슬이 풀리며 한 번 덜컥 걸렸다가 무게로 빨라지는 움직임.
        [SerializeField] private AnimationCurve _portcullisCurve = new AnimationCurve(
            new Keyframe(0f, 0f), new Keyframe(0.14f, 0.03f), new Keyframe(0.26f, 0.03f), new Keyframe(1f, 1f, 0.8f, 0f));

        [Header("문짝")]
        [SerializeField] private float _doorPause = 0.35f;
        // 왼쪽 문짝의 회전 각. 오른쪽은 반대로 돈다. 모델에서 바깥으로 열리면 부호를 바꾼다.
        [SerializeField] private float _doorAngle = 100f;
        [SerializeField] private float _doorTime = 3f;
        // 두 문짝이 똑같이 움직이면 기계처럼 보여 오른쪽을 조금 늦게 민다.
        [SerializeField] private float _doorStagger = 0.25f;
        // 무겁게 출발해 밀리다가, 살짝 넘어간 뒤 제자리에 앉는다.
        [SerializeField] private AnimationCurve _doorCurve = new AnimationCurve(
            new Keyframe(0f, 0f), new Keyframe(0.4f, 0.28f, 1.4f, 1.4f), new Keyframe(0.82f, 1.025f), new Keyframe(1f, 1f));

        public event Action OnOpened;

        private void OnEnable()
        {
            _gameManager.OnGameEnded += HandleGameEnded;
        }

        private void OnDisable()
        {
            _gameManager.OnGameEnded -= HandleGameEnded;
        }

        private void HandleGameEnded(bool won)
        {
            if (won) StartCoroutine(Open());
        }

        private IEnumerator Open()
        {
            Vector3[] portcullisStart = new Vector3[_gates.Length];
            Quaternion[] leftStart = new Quaternion[_gates.Length];
            Quaternion[] rightStart = new Quaternion[_gates.Length];
            for (int i = 0; i < _gates.Length; i++)
            {
                portcullisStart[i] = _gates[i].Portcullis.position;
                leftStart[i] = _gates[i].DoorLeft.rotation;
                rightStart[i] = _gates[i].DoorRight.rotation;
                if (_openBackMaterial != null) _gates[i].Back.sharedMaterial = _openBackMaterial;
            }

            yield return new WaitForSeconds(_openDelay);

            yield return Animate(_portcullisTime, elapsed =>
            {
                float drop = _portcullisDrop * _portcullisCurve.Evaluate(elapsed / _portcullisTime);
                for (int i = 0; i < _gates.Length; i++)
                    _gates[i].Portcullis.position = portcullisStart[i] + Vector3.down * drop;
            });

            yield return new WaitForSeconds(_doorPause);

            // 모델의 로컬 축이 어떻게 들어와도 문은 세로축으로 돌아야 해서 월드 up을 기준으로 돌린다.
            yield return Animate(_doorTime + _doorStagger, elapsed =>
            {
                float left = _doorAngle * _doorCurve.Evaluate(Mathf.Clamp01(elapsed / _doorTime));
                float right = _doorAngle * _doorCurve.Evaluate(Mathf.Clamp01((elapsed - _doorStagger) / _doorTime));
                for (int i = 0; i < _gates.Length; i++)
                {
                    _gates[i].DoorLeft.rotation = Quaternion.AngleAxis(left, Vector3.up) * leftStart[i];
                    _gates[i].DoorRight.rotation = Quaternion.AngleAxis(-right, Vector3.up) * rightStart[i];
                }
            });

            OnOpened?.Invoke();
        }

        private static IEnumerator Animate(float duration, Action<float> apply)
        {
            float elapsed = 0f;
            while (elapsed < duration)
            {
                apply(elapsed);
                yield return null;
                elapsed += Time.deltaTime;
            }
            apply(duration);
        }
    }
}
