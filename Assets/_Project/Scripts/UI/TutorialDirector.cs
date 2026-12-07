using System.Collections;
using UnityEngine;
using UnityEngine.Events;
using UnityEngine.SceneManagement;
using UnityEngine.UI;
using BossRaid.Player;

namespace BossRaid.UI
{
    // 단계별 지시를 띄우고, 그 행동 하나만 세어 다음 단계로 넘긴다. 허수아비 피격 여부와는 무관하다.
    public class TutorialDirector : MonoBehaviour
    {
        [SerializeField] private TutorialStep[] _steps;
        [SerializeField] private Text _instructionLabel;
        [SerializeField] private string _nextSceneName = "Scene_Lobby";
        [SerializeField] private float _stepDelay = 1f;
        [SerializeField] private float _moveRequiredSeconds = 2f;
        [SerializeField] private float _moveInputThreshold = 0.01f;

        [SerializeField] private PlayerController _controller;
        [SerializeField] private PlayerCombat _combat;
        [SerializeField] private PlayerFlask _flask;
        // 비어 있으면 락온 단계는 건너뛴다.
        [SerializeField] private LockOn _lockOn;
        [SerializeField] private ScreenFade _fade;
        // 물약은 체력이 가득 차 있으면 마실 수 없어서, 이 단계가 시작될 때 체력을 깎는 용도로 쓴다.
        [SerializeField] private UnityEvent _onFlaskStepStarted;
        // 시간 초과로 넘어간 단계에는 울리지 않도록, 실제 입력으로 끝난 경우에만 부른다.
        [SerializeField] private UnityEvent _onStepCompleted;

        private TutorialAction _currentAction;
        private bool _counting;
        private int _count;
        private bool _subscribed;
        private bool _stepDone;
        private bool _completedAny;

        private void OnEnable()
        {
            Subscribe();
        }

        private void OnDisable()
        {
            Unsubscribe();
        }

        private void Start()
        {
            StartCoroutine(RunSteps());
        }

        private void Subscribe()
        {
            if (_subscribed) return;
            _subscribed = true;

            if (_combat != null) _combat.OnAttackStarted += HandleAttackStarted;
            if (_controller != null) _controller.OnDodgeStarted += HandleDodgeStarted;
            if (_flask != null) _flask.OnDrinkStarted += HandleDrinkStarted;
        }

        private void Unsubscribe()
        {
            if (!_subscribed) return;
            _subscribed = false;

            if (_combat != null) _combat.OnAttackStarted -= HandleAttackStarted;
            if (_controller != null) _controller.OnDodgeStarted -= HandleDodgeStarted;
            if (_flask != null) _flask.OnDrinkStarted -= HandleDrinkStarted;
        }

        private void HandleAttackStarted(PlayerCombat.AttackData data, int index)
        {
            Count(TutorialAction.Attack);
        }

        private void HandleDodgeStarted(float duration)
        {
            Count(TutorialAction.Dodge);
        }

        private void HandleDrinkStarted(float duration)
        {
            Count(TutorialAction.DrinkFlask);
        }

        // 일시정지 중 눌린 입력이나 다른 단계의 행동은 세지 않는다.
        private void Count(TutorialAction action)
        {
            if (!_counting || _currentAction != action || Time.timeScale <= 0f) return;
            _count++;
        }

        private IEnumerator RunSteps()
        {
            if (_steps != null)
            {
                for (int i = 0; i < _steps.Length; i++)
                {
                    TutorialStep step = _steps[i];
                    if (step == null || !CanRun(step.Action)) continue;

                    if (_instructionLabel != null) _instructionLabel.text = step.Instruction;

                    _currentAction = step.Action;
                    _count = 0;
                    _counting = true;
                    _stepDone = false;
                    if (step.Action == TutorialAction.DrinkFlask) _onFlaskStepStarted?.Invoke();
                    Coroutine waiter = StartCoroutine(RunWaiter(step));
                    float elapsed = 0f;
                    while (!_stepDone)
                    {
                        // 일시정지 중에는 시간이 흐르지 않아 제한 시간도 줄지 않는다.
                        elapsed += Time.deltaTime;
                        if (step.TimeoutSeconds > 0f && elapsed >= step.TimeoutSeconds) break;
                        yield return null;
                    }
                    _counting = false;

                    if (!_stepDone)
                    {
                        StopCoroutine(waiter);
                        continue;
                    }

                    _completedAny = true;
                    _onStepCompleted?.Invoke();
                    yield return new WaitForSeconds(_stepDelay);
                }
            }

            Finish();
        }

        private IEnumerator RunWaiter(TutorialStep step)
        {
            yield return WaitForStep(step);
            _stepDone = true;
        }

        // 연결이 빠진 단계에서 영영 막히지 않도록 건너뛴다.
        private bool CanRun(TutorialAction action)
        {
            switch (action)
            {
                case TutorialAction.Move: return _controller != null;
                case TutorialAction.LockOn: return _lockOn != null;
                case TutorialAction.Attack: return _combat != null;
                case TutorialAction.Dodge: return _controller != null;
                case TutorialAction.DrinkFlask: return _flask != null;
                default: return false;
            }
        }

        private IEnumerator WaitForStep(TutorialStep step)
        {
            switch (step.Action)
            {
                case TutorialAction.Move:
                    return WaitForMove();
                case TutorialAction.LockOn:
                    return WaitForLockOn(step.RequiredCount);
                default:
                    return WaitForCount(step.RequiredCount);
            }
        }

        private IEnumerator WaitForCount(int required)
        {
            while (_count < required) yield return null;
        }

        private IEnumerator WaitForMove()
        {
            float moved = 0f;
            while (moved < _moveRequiredSeconds)
            {
                // 일시정지 중에는 deltaTime이 0이라 쌓이지 않는다.
                if (_controller != null && Time.timeScale > 0f
                    && _controller.MoveInput.sqrMagnitude > _moveInputThreshold)
                {
                    moved += Time.deltaTime;
                }
                yield return null;
            }
        }

        // 락온은 이벤트가 없어 LockOn.HasTarget이 꺼짐에서 켜짐으로 바뀌는 순간을 한 번으로 센다.
        private IEnumerator WaitForLockOn(int required)
        {
            bool wasLocked = _lockOn != null && _lockOn.HasTarget;
            int locks = 0;
            while (locks < required)
            {
                bool locked = _lockOn != null && _lockOn.HasTarget;
                if (locked && !wasLocked && Time.timeScale > 0f) locks++;
                wasLocked = locked;
                yield return null;
            }
        }

        private void Finish()
        {
            // 한 단계도 실제 입력으로 끝내지 못했다면 완료로 기록하지 않는다. 씬은 옮겨 갇히지 않게 한다.
            if (_completedAny) TutorialProgress.MarkDone();
            if (_fade != null) _fade.FadeOutThen(LoadNext);
            else LoadNext();
        }

        // 일시정지한 채 씬을 옮기면 멈춘 시간이 다음 씬까지 남는다.
        private void LoadNext()
        {
            Time.timeScale = 1f;
            SceneManager.LoadScene(_nextSceneName);
        }
    }
}
