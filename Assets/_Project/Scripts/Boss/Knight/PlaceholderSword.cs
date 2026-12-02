using System;
using System.Collections;
using UnityEngine;

namespace BossRaid.Boss
{
    // 모델과 모션이 생기기 전까지, 상자 검의 각도만으로 예비 동작과 타격을 읽을 수 있게 한다.
    public class PlaceholderSword : MonoBehaviour
    {
        [SerializeField] private Transform _pivot;
        [SerializeField] private Vector3 _restAngles = new Vector3(20f, 0f, 0f);
        [SerializeField] private Vector3 _windupAngles = new Vector3(-120f, 0f, 0f);
        [SerializeField] private Vector3 _strikeAngles = new Vector3(100f, 0f, 0f);
        [SerializeField] private float _strikeTime = 0.08f;
        [SerializeField] private float _restTime = 0.25f;
        // 내려친 자세를 잠깐 남겨야 타격이 눈에 보인다.
        [SerializeField] private float _strikeHoldTime = 0.4f;
        // 검만 돌지 않도록 pivot과 같은 박자로 함께 도는 관절들(늑대의 몸통·목).
        [SerializeField] private Follower[] _followers = new Follower[0];

        [Serializable]
        private struct Follower
        {
            [SerializeField] private Transform _joint;
            [SerializeField] private Vector3 _restAngles;
            [SerializeField] private Vector3 _windupAngles;
            [SerializeField] private Vector3 _strikeAngles;

            public Transform Joint => _joint;
            public Vector3 RestAngles => _restAngles;
            public Vector3 WindupAngles => _windupAngles;
            public Vector3 StrikeAngles => _strikeAngles;
        }

        private enum Pose { Rest, Windup, Strike }

        private Quaternion[] _starts;
        private Coroutine _routine;

        private void Awake()
        {
            _starts = new Quaternion[_followers.Length];
        }

        public void Windup(float duration)
        {
            MoveTo(Pose.Windup, duration);
        }

        public void Strike()
        {
            Strike(_strikeHoldTime);
        }

        // 도약 내려찍기처럼 빈틈 내내 검이 박혀 있어야 하는 공격은 유지 시간을 직접 정한다.
        public void Strike(float holdTime)
        {
            if (!Restart()) return;

            _routine = StartCoroutine(StrikeThenRest(holdTime));
        }

        public void Rest()
        {
            MoveTo(Pose.Rest, _restTime);
        }

        private void MoveTo(Pose pose, float duration)
        {
            if (!Restart()) return;

            _routine = StartCoroutine(Rotate(pose, duration));
        }

        private bool Restart()
        {
            // 검이 든 몸이 꺼져 있으면(페이즈 전환 뒤) 코루틴을 시작할 수 없다.
            if (!isActiveAndEnabled) return false;

            if (_routine != null) StopCoroutine(_routine);
            _routine = null;
            return true;
        }

        private IEnumerator StrikeThenRest(float holdTime)
        {
            yield return Rotate(Pose.Strike, _strikeTime);
            yield return new WaitForSeconds(holdTime);
            yield return Rotate(Pose.Rest, _restTime);
        }

        private IEnumerator Rotate(Pose pose, float duration)
        {
            Quaternion start = _pivot.localRotation;
            for (int i = 0; i < _followers.Length; i++) _starts[i] = _followers[i].Joint.localRotation;

            float elapsed = 0f;
            while (elapsed < duration)
            {
                elapsed += Time.deltaTime;
                Apply(pose, start, elapsed / duration);
                yield return null;
            }
            Apply(pose, start, 1f);
        }

        private void Apply(Pose pose, Quaternion pivotStart, float t)
        {
            _pivot.localRotation = Quaternion.Slerp(pivotStart, Goal(pose, _restAngles, _windupAngles, _strikeAngles), t);
            for (int i = 0; i < _followers.Length; i++)
            {
                Follower follower = _followers[i];
                Quaternion goal = Goal(pose, follower.RestAngles, follower.WindupAngles, follower.StrikeAngles);
                follower.Joint.localRotation = Quaternion.Slerp(_starts[i], goal, t);
            }
        }

        private static Quaternion Goal(Pose pose, Vector3 rest, Vector3 windup, Vector3 strike)
        {
            Vector3 angles = pose == Pose.Windup ? windup : pose == Pose.Strike ? strike : rest;
            return Quaternion.Euler(angles);
        }
    }
}
