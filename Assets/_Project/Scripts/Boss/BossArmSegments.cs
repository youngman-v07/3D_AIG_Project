using UnityEngine;

namespace BossRaid.Boss
{
    // 팔 석판을 사슬처럼 다뤄, 관절이 움직이면 석판이 한 박자 늦게 따라오고 팔꿈치 굽힘이 석판 사이로 나뉘어 휘게 한다.
    // BossMotion이 관절 회전을 정한 뒤에 덧입혀야 하므로 실행 순서를 뒤로 미룬다.
    [DefaultExecutionOrder(100)]
    public class BossArmSegments : MonoBehaviour
    {
        // 석판과 같은 높이에 붙은 발광 표식은 그 석판과 한 몸으로 움직여야 해서 짝으로 묶는다.
        private class Link
        {
            public Transform Slab;
            public Transform Rune;
            public Vector3 SlabPos, RunePos;
            public Quaternion SlabRot, RuneRot;
            public Vector3 Joint;
            public float Weight;
        }

        private class Chain
        {
            public Transform Pivot;
            public Transform Next;
            public Vector3 NextRestPos;
            public Link[] Links;
            public Quaternion LastRotation;
            public Vector2 Offset, Velocity;
            public float Curl;
        }

        [SerializeField] private Transform _modelRoot;
        // 관절이 돈 만큼 석판이 반대로 남는 비율. 클수록 묵직하게 끌려온다.
        [SerializeField] private float _lagGain = 0.6f;
        [SerializeField] private float _stiffness = 90f;
        [SerializeField] private float _damping = 11f;
        // 각도가 너무 커지면 석판 사이가 벌어져 보여서 자른다.
        [SerializeField] private float _maxOffset = 14f;
        // 다음 관절(팔꿈치·손목) 굽힘 중 석판 사이로 나눠 미리 휘는 비율.
        [SerializeField, Range(0f, 0.6f)] private float _curl = 0.25f;

        private Chain[] _chains;

        private void Awake()
        {
            _chains = new[]
            {
                Build("ArmPivot_L", "ElbowPivot_L", 1, 3),
                Build("ArmPivot_R", "ElbowPivot_R", 1, 3),
                Build("ElbowPivot_L", "WristPivot_L", 4, 5),
                Build("ElbowPivot_R", "WristPivot_R", 4, 5),
            };
        }

        private Chain Build(string pivotName, string nextName, int first, int last)
        {
            Transform pivot = FindDeep(_modelRoot, pivotName);
            string side = pivotName.Substring(pivotName.Length - 2);
            var chain = new Chain
            {
                Pivot = pivot,
                Next = FindDeep(pivot, nextName),
                Links = new Link[last - first + 1],
                LastRotation = pivot.localRotation,
            };
            chain.NextRestPos = chain.Next.localPosition;

            Vector3 previousJoint = Vector3.zero;
            for (int i = 0; i < chain.Links.Length; i++)
            {
                int n = first + i;
                Transform slab = FindDeep(pivot, "ArmSlab" + n + side);
                Transform rune = FindDeep(pivot, "Rune" + n + side);
                // 관절점은 앞 석판과 이 석판 중심의 가운데. 첫 석판은 피벗과 사이 가운데로 잡는다.
                Vector3 joint = (previousJoint + slab.localPosition) * 0.5f;
                previousJoint = slab.localPosition;
                chain.Links[i] = new Link
                {
                    Slab = slab, Rune = rune,
                    SlabPos = slab.localPosition, SlabRot = slab.localRotation,
                    RunePos = rune.localPosition, RuneRot = rune.localRotation,
                    Joint = joint,
                    // 끝으로 갈수록 더 늦게 따라와 채찍처럼 보인다.
                    Weight = (i + 1f) / chain.Links.Length,
                };
            }
            return chain;
        }

        private void LateUpdate()
        {
            float dt = Time.deltaTime;
            if (dt <= 0f) return;

            for (int c = 0; c < _chains.Length; c++)
            {
                Chain chain = _chains[c];
                UpdateSpring(chain, dt);
                Apply(chain);
            }
        }

        private void UpdateSpring(Chain chain, float dt)
        {
            Quaternion delta = Quaternion.Inverse(chain.LastRotation) * chain.Pivot.localRotation;
            chain.LastRotation = chain.Pivot.localRotation;
            Vector3 euler = delta.eulerAngles;
            Vector2 turn = new Vector2(Mathf.DeltaAngle(0f, euler.x), Mathf.DeltaAngle(0f, euler.z));

            chain.Offset -= turn * _lagGain;
            chain.Velocity += (-_stiffness * chain.Offset - _damping * chain.Velocity) * dt;
            chain.Offset += chain.Velocity * dt;
            chain.Offset = Vector2.ClampMagnitude(chain.Offset, _maxOffset);

            // 다음 관절이 굽은 만큼의 일부를 석판 사이로 나눈다. 다음 관절 자체 굽힘은 그대로 두어 손 위치가 크게 바뀌지 않게 한다.
            Vector3 nextEuler = chain.Next.localEulerAngles;
            chain.Curl = Mathf.DeltaAngle(0f, nextEuler.x) * _curl / chain.Links.Length;
        }

        private void Apply(Chain chain)
        {
            Quaternion total = Quaternion.identity;
            Vector3 jointNow = chain.Links[0].Joint;
            Vector3 jointRest = chain.Links[0].Joint;

            for (int i = 0; i < chain.Links.Length; i++)
            {
                Link link = chain.Links[i];
                if (i > 0)
                {
                    jointNow = jointNow + total * (link.Joint - jointRest);
                    jointRest = link.Joint;
                }

                float x = chain.Offset.x * link.Weight + chain.Curl;
                float z = chain.Offset.y * link.Weight;
                total = total * Quaternion.Euler(x, 0f, z);

                link.Slab.localPosition = jointNow + total * (link.SlabPos - jointRest);
                link.Slab.localRotation = total * link.SlabRot;
                link.Rune.localPosition = jointNow + total * (link.RunePos - jointRest);
                link.Rune.localRotation = total * link.RuneRot;
            }

            // 다음 관절도 마지막 석판 끝에 붙어 가야 석판과 팔 아래쪽 사이가 벌어지지 않는다.
            chain.Next.localPosition = jointNow + total * (chain.NextRestPos - jointRest);
            chain.Next.localRotation = total * chain.Next.localRotation;
        }

        private static Transform FindDeep(Transform parent, string name)
        {
            if (parent.name == name) return parent;
            for (int i = 0; i < parent.childCount; i++)
            {
                Transform found = FindDeep(parent.GetChild(i), name);
                if (found != null) return found;
            }
            return null;
        }
    }
}
