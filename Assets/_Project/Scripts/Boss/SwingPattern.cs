using System.Collections;
using BossRaid.Common;
using UnityEngine;

namespace BossRaid.Boss
{
    public class SwingPattern : BossPattern
    {
        private const int MaxHitBuffer = 8;
        private const float MinFacingSqrDistance = 0.0001f;

        [SerializeField] private float _radius = 8f;
        [SerializeField, Range(1f, 360f)] private float _angle = 120f;
        [SerializeField] private int _damage = 20;
        [SerializeField, Min(1)] private int _hitCount = 2;
        [SerializeField] private float _hitInterval = 0.3f;
        [SerializeField] private float _telegraphTime = 2.2f;
        [SerializeField, Range(0f, 1f)] private float _startAlpha = 0.1f;
        [SerializeField, Range(0f, 1f)] private float _endAlpha = 0.6f;
        [SerializeField] private Color _telegraphColor = Color.red;
        // 바닥과 겹쳐 깜빡이는 Z-fighting을 피하려고 살짝 띄운다.
        [SerializeField] private float _groundOffset = 0.02f;
        [SerializeField, Min(3)] private int _arcSegments = 24;
        [SerializeField] private LayerMask _targetMask;
        [SerializeField] private MeshRenderer _telegraphRenderer;

        // 내려찍기와 같은 머티리얼(Sprites/Default)을 쓰므로 같은 색상 속성을 쓴다.
        private static readonly int ColorId = Shader.PropertyToID("_Color");

        private readonly Collider[] _hitBuffer = new Collider[MaxHitBuffer];
        private readonly IDamageable[] _damagedBuffer = new IDamageable[MaxHitBuffer];
        private MaterialPropertyBlock _block;
        private Transform _telegraphTransform;
        private Mesh _sectorMesh;

        private void Awake()
        {
            _block = new MaterialPropertyBlock();
            _telegraphTransform = _telegraphRenderer.transform;
            _sectorMesh = BuildSectorMesh();
            _telegraphRenderer.GetComponent<MeshFilter>().sharedMesh = _sectorMesh;
            _telegraphRenderer.enabled = false;
        }

        private void OnDestroy()
        {
            if (_sectorMesh != null) Destroy(_sectorMesh);
        }

        public override IEnumerator Execute(Transform target)
        {
            FaceTarget(target);
            yield return ShowTelegraph();

            for (int i = 0; i < _hitCount; i++)
            {
                ApplyDamage();
                if (i < _hitCount - 1) yield return new WaitForSeconds(_hitInterval);
            }

            // 연타 사이에 예고가 사라지면 두 번째 타격 범위를 읽을 수 없어서 마지막 타격까지 유지한다.
            _telegraphRenderer.enabled = false;
        }

        // 예고 방향을 시작 시점에 고정해야 플레이어가 보고 피할 수 있다.
        private void FaceTarget(Transform target)
        {
            Vector3 toTarget = target.position - transform.position;
            toTarget.y = 0f;
            if (toTarget.sqrMagnitude < MinFacingSqrDistance) return;

            transform.rotation = Quaternion.LookRotation(toTarget);
        }

        private IEnumerator ShowTelegraph()
        {
            _telegraphTransform.position = new Vector3(transform.position.x, _groundOffset, transform.position.z);
            _telegraphTransform.rotation = Quaternion.Euler(0f, transform.eulerAngles.y, 0f);
            // 부채꼴 메시의 반지름이 1이라 스케일이 곧 반경이 된다.
            _telegraphTransform.localScale = new Vector3(_radius, 1f, _radius);

            SetAlpha(_startAlpha);
            _telegraphRenderer.enabled = true;

            float elapsed = 0f;
            while (elapsed < _telegraphTime)
            {
                elapsed += Time.deltaTime;
                SetAlpha(Mathf.Lerp(_startAlpha, _endAlpha, elapsed / _telegraphTime));
                yield return null;
            }
        }

        private Mesh BuildSectorMesh()
        {
            Vector3[] vertices = new Vector3[_arcSegments + 2];
            int[] triangles = new int[_arcSegments * 3];

            vertices[0] = Vector3.zero;
            float halfAngle = _angle * 0.5f * Mathf.Deg2Rad;
            for (int i = 0; i <= _arcSegments; i++)
            {
                float arcAngle = Mathf.Lerp(-halfAngle, halfAngle, (float)i / _arcSegments);
                vertices[i + 1] = new Vector3(Mathf.Sin(arcAngle), 0f, Mathf.Cos(arcAngle));
            }

            for (int i = 0; i < _arcSegments; i++)
            {
                triangles[i * 3] = 0;
                triangles[i * 3 + 1] = i + 1;
                triangles[i * 3 + 2] = i + 2;
            }

            Mesh mesh = new Mesh { name = "SwingSector" };
            mesh.vertices = vertices;
            mesh.triangles = triangles;
            mesh.RecalculateBounds();
            return mesh;
        }

        private void SetAlpha(float alpha)
        {
            Color color = _telegraphColor;
            color.a = alpha;
            _telegraphRenderer.GetPropertyBlock(_block);
            _block.SetColor(ColorId, color);
            _telegraphRenderer.SetPropertyBlock(_block);
        }

        private void ApplyDamage()
        {
            Vector3 origin = transform.position;
            Vector3 forward = transform.forward;
            float halfAngle = _angle * 0.5f;

            int hitCount = Physics.OverlapSphereNonAlloc(
                origin, _radius, _hitBuffer, _targetMask, QueryTriggerInteraction.Ignore);

            // 한 번의 타격은 대상당 1회만 데미지를 준다. 연타는 타격마다 새로 센다.
            int damagedCount = 0;
            for (int i = 0; i < hitCount; i++)
            {
                Vector3 closest = _hitBuffer[i].ClosestPoint(origin);
                Vector3 flat = closest - origin;
                flat.y = 0f;

                // 보스 몸 안쪽까지 들어온 대상은 방향이 정해지지 않으므로 맞은 것으로 본다.
                if (flat.sqrMagnitude > MinFacingSqrDistance && Vector3.Angle(forward, flat) > halfAngle) continue;

                IDamageable damageable = _hitBuffer[i].GetComponentInParent<IDamageable>();
                if (damageable == null || Contains(damageable, damagedCount)) continue;

                _damagedBuffer[damagedCount++] = damageable;
                damageable.TakeDamage(_damage, closest);
            }
        }

        private bool Contains(IDamageable damageable, int count)
        {
            for (int i = 0; i < count; i++)
            {
                if (_damagedBuffer[i] == damageable) return true;
            }
            return false;
        }
    }
}
