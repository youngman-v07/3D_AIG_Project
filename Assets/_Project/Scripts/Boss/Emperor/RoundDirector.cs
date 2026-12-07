using System;
using System.Collections;
using System.Collections.Generic;
using BossRaid.Common;
using UnityEngine;
using UnityEngine.AI;
using UnityEngine.Events;

namespace BossRaid.Boss
{
    // 1페이즈의 검투사 라운드를 진행한다. 검투사를 다 처치하거나 제한 시간이 지나면 다음 라운드로 넘어간다.
    public class RoundDirector : MonoBehaviour
    {
        [Serializable]
        public class GladiatorGroup
        {
            [SerializeField] private MinionController _prefab;
            [SerializeField, Min(1)] private int _count = 1;

            public MinionController Prefab => _prefab;
            public int Count => _count;
        }

        // StageGates에는 게이트 하나만 여는 공개 메서드가 없어서, 열림 연출은 씬에서 이벤트로 연결한다.
        [Serializable]
        public class SpawnGate
        {
            [SerializeField] private Transform _spawnPoint;
            [SerializeField] private UnityEvent _onOpen;

            public Transform SpawnPoint => _spawnPoint;
            public UnityEvent OnOpen => _onOpen;
        }

        // 화로·기둥 낙하 같은 환경 장치는 라운드 시작과 끝 이벤트에 씬에서 연결한다.
        [Serializable]
        public class RoundData
        {
            [SerializeField] private GladiatorGroup[] _groups;
            [SerializeField] private UnityEvent _onRoundBegin;
            [SerializeField] private UnityEvent _onRoundEnd;

            public GladiatorGroup[] Groups => _groups;
            public UnityEvent OnRoundBegin => _onRoundBegin;
            public UnityEvent OnRoundEnd => _onRoundEnd;
        }

        [SerializeField] private Transform _target;
        [SerializeField] private GameManager _gameManager;
        [SerializeField] private RoundData[] _rounds;
        [SerializeField] private SpawnGate[] _gates;
        [SerializeField] private float _roundTimeLimit = 60f;
        [SerializeField] private float _spawnInterval = 0.6f;
        [SerializeField] private float _betweenRoundsDelay = 2f;
        [SerializeField] private float _spawnSampleDistance = 2f;

        private readonly List<MinionController> _alive = new List<MinionController>();
        private Coroutine _routine;
        private RoundData _activeRound;
        private int _nextGate;

        public int RoundCount => _rounds != null ? _rounds.Length : 0;

        public event Action<int, int> OnRoundStarted;
        public event Action OnAllRoundsCleared;

        private void OnEnable()
        {
            if (_gameManager != null) _gameManager.OnGameEnded += HandleGameEnded;
        }

        private void OnDisable()
        {
            if (_gameManager != null) _gameManager.OnGameEnded -= HandleGameEnded;
        }

        // 씬 정리 중에는 다른 오브젝트가 이미 파괴됐을 수 있어 씬 이벤트(OnRoundEnd)는 부르지 않는다.
        private void OnDestroy()
        {
            StopAndClear();
        }

        public void Begin()
        {
            if (_rounds == null || _rounds.Length == 0 || _gates == null || _gates.Length == 0) return;

            Abort();
            _nextGate = 0;
            _routine = StartCoroutine(RunRounds());
        }

        public void Abort()
        {
            StopAndClear();
            EndActiveRound();
        }

        private void StopAndClear()
        {
            if (_routine != null)
            {
                StopCoroutine(_routine);
                _routine = null;
            }
            ClearGladiators();
        }

        private void HandleGameEnded(bool won)
        {
            Abort();
        }

        private IEnumerator RunRounds()
        {
            for (int i = 0; i < _rounds.Length; i++)
            {
                RoundData round = _rounds[i];
                OnRoundStarted?.Invoke(i + 1, _rounds.Length);
                _activeRound = round;
                round.OnRoundBegin.Invoke();

                yield return RunRound(round);

                ClearGladiators();
                EndActiveRound();
                if (i < _rounds.Length - 1) yield return new WaitForSeconds(_betweenRoundsDelay);
            }

            _routine = null;
            OnAllRoundsCleared?.Invoke();
        }

        // 중단돼도 켜 둔 화로·기둥 낙하가 남지 않도록 시작한 라운드는 반드시 끝 이벤트를 부른다.
        private void EndActiveRound()
        {
            if (_activeRound == null) return;
            RoundData round = _activeRound;
            _activeRound = null;
            round.OnRoundEnd.Invoke();
        }

        private IEnumerator RunRound(RoundData round)
        {
            float elapsed = 0f;
            for (int g = 0; g < round.Groups.Length; g++)
            {
                for (int n = 0; n < round.Groups[g].Count; n++)
                {
                    Spawn(round.Groups[g].Prefab);
                    // 스폰 중에도 제한 시간은 흐른다.
                    yield return new WaitForSeconds(_spawnInterval);
                    elapsed += _spawnInterval;
                }
            }

            while (HasLiveGladiator() && elapsed < _roundTimeLimit)
            {
                elapsed += Time.deltaTime;
                yield return null;
            }
        }

        // 외부에서 파괴됐거나 꺼진 검투사는 OnDied가 오지 않으므로, 개수 대신 실제 생존 여부로 라운드 끝을 판단한다.
        private bool HasLiveGladiator()
        {
            _alive.RemoveAll(gladiator => gladiator == null || !gladiator.gameObject.activeInHierarchy);
            return _alive.Count > 0;
        }

        private void Spawn(MinionController prefab)
        {
            if (prefab == null) return;

            SpawnGate gate = _gates[_nextGate];
            _nextGate = (_nextGate + 1) % _gates.Length;
            gate.OnOpen.Invoke();

            Vector3 position = gate.SpawnPoint.position;
            if (NavMesh.SamplePosition(position, out NavMeshHit hit, _spawnSampleDistance, NavMesh.AllAreas)) position = hit.position;

            MinionController gladiator = Instantiate(prefab, position, gate.SpawnPoint.rotation);
            gladiator.Init(_target, _gameManager);
            gladiator.OnDied += HandleGladiatorDied;
            _alive.Add(gladiator);
        }

        private void HandleGladiatorDied(MinionController gladiator)
        {
            gladiator.OnDied -= HandleGladiatorDied;
            _alive.Remove(gladiator);
            Destroy(gladiator.gameObject);
        }

        private void ClearGladiators()
        {
            for (int i = 0; i < _alive.Count; i++)
            {
                if (_alive[i] == null) continue;
                _alive[i].OnDied -= HandleGladiatorDied;
                Destroy(_alive[i].gameObject);
            }
            _alive.Clear();
        }
    }
}
