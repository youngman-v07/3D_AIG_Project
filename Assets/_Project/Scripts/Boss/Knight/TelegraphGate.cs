using System.Collections;
using UnityEngine;

namespace BossRaid.Boss
{
    // 두 마리의 예고가 겹치면 무엇을 피할지 읽을 수 없어서, 한 번에 한쪽만 예고를 띄우게 한다.
    public class TelegraphGate : MonoBehaviour
    {
        private object _owner;

        public bool IsFree => _owner == null;

        public IEnumerator Acquire(object owner)
        {
            while (_owner != null && _owner != owner) yield return null;
            _owner = owner;
        }

        // 공격이 중간에 끊긴 쪽이 불러도 남의 잠금은 풀지 않는다.
        public void Release(object owner)
        {
            if (_owner == owner) _owner = null;
        }
    }
}
