using System.Collections.Generic;
using UnityEngine;

namespace BossRaid.Boss
{
    // 낙뢰·창처럼 한 패턴 안에서 여러 개가 반복 생성/제거되는 연출용 오브젝트를 재사용한다. (풀링 대상)
    public class SummonPool : MonoBehaviour
    {
        [SerializeField] private GameObject _prefab;
        [SerializeField, Min(0)] private int _initialCount = 32;

        private readonly Stack<GameObject> _free = new Stack<GameObject>();
        private readonly List<GameObject> _active = new List<GameObject>();

        private void Awake()
        {
            for (int i = 0; i < _initialCount; i++) _free.Push(Create());
        }

        public GameObject Rent(Vector3 position, Quaternion rotation)
        {
            GameObject instance = null;
            // 씬 정리 등으로 파괴된 항목이 남아 있을 수 있어 건너뛴다.
            while (instance == null && _free.Count > 0) instance = _free.Pop();
            if (instance == null) instance = Create();
            instance.transform.SetPositionAndRotation(position, rotation);
            instance.SetActive(true);
            _active.Add(instance);
            return instance;
        }

        public void Return(GameObject instance)
        {
            // 풀이 빌려주지 않은 오브젝트가 두 번 쌓이지 않게 한다.
            if (instance == null || !_active.Remove(instance)) return;

            instance.SetActive(false);
            _free.Push(instance);
        }

        public void ReturnAll()
        {
            for (int i = _active.Count - 1; i >= 0; i--)
            {
                GameObject instance = _active[i];
                if (instance == null) continue;

                instance.SetActive(false);
                _free.Push(instance);
            }
            _active.Clear();
        }

        private GameObject Create()
        {
            GameObject instance = Instantiate(_prefab, transform);
            instance.SetActive(false);
            return instance;
        }
    }
}
