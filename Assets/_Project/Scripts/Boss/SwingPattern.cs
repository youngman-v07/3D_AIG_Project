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
        // 플레이어의 피격 무적 시간(기획 0.5초, 현재 0.6초)보다 길어야 2타가 무적에 막히지 않는다.
        [SerializeField] private float _hitInterval = 0.7f;
        [SerializeField] private float _telegraphTime = 2.2f;
        [SerializeField, Range(0f, 1f)] private float _outlineAlpha = 0.2f;
        [SerializeField, Range(0f, 1f)] private float _fillAlpha = 0.6f;
        [SerializeField] private Color _telegraphColor = Color.red;
        // 바닥과 겹쳐 깜빡이는 Z-fighting을 피하려고 살짝 띄운다.
        [SerializeField] private float _groundOffset = 0.02f;
        // 채움 부채꼴이 범위 부채꼴과 같은 높이면 서로 Z-fighting이 나서 조금 더 띄운다.
        [SerializeField] private float _fillHeightOffset = 0.01f;
        [SerializeField, Min(3)] private int _arcSegments = 24;
        [SerializeField] private LayerMask _targetMask;
        // 전체 피해 범위를 보여 주는 부채꼴. 기존 씬 참조를 유지하려고 이름을 바꾸지 않았다.
        [SerializeField] private MeshRenderer _telegraphRenderer;
        [SerializeField] private MeshRenderer _fillRenderer;

        // 내려찍기와 같은 머티리얼(Sprites/Default)을 쓰므로 같은 색상 속성을 쓴다.
        private static readonly int ColorId = Shader.PropertyToID("_Color");

        private readonly Collider[] _hitBuffer = new Collider[MaxHitBuffer];
        private readonly IDamageable[] _damagedBuffer = new IDamageable[MaxHitBuffer];
        private MaterialPropertyBlock _block;
        private Transform _telegraphTransform;
        private Transform _fillTransform;
        private Mesh _sectorMesh;
        private BossMotion _motion;

        private void Awake()
        {
            _block = new MaterialPropertyBlock();
            _motion = GetComponent<BossMotion>();
            _telegraphTransform = _telegraphRenderer.transform;
            _fillTransform = _fillRenderer.transform;
            _sectorMesh = BuildSectorMesh();
            _telegraphRenderer.GetComponent<MeshFilter>().sharedMesh = _sectorMesh;
            _fillRenderer.GetComponent<MeshFilter>().sharedMesh = _sectorMesh;
            SetTelegraphVisible(false);
        }

        private void OnDestroy()
        {
            if (_sectorMesh != null) Destroy(_sectorMesh);
        }

        public override IEnumerator Execute(Transform target)
        {
            FaceTarget(target);
            // 모션의 2타 타이밍은 시트의 연타 간격(0.7초) 기준이다. 간격을 바꾸면 모션도 함께 맞춰야 한다.
            _motion.Play(MotionClipId.Swing, _telegraphTime);
            yield return ShowTelegraph();

            for (int i = 0; i < _hitCount; i++)
            {
                ApplyDamage();
                if (i < _hitCount - 1) yield return new WaitForSeconds(_hitInterval);
            }

            // 연타 사이에 예고가 사라지면 두 번째 타격 범위를 읽을 수 없어서 마지막 타격까지 유지한다.
            SetTelegraphVisible(false);
        }

        public override void Cancel()
        {
            SetTelegraphVisible(false);
            _motion.Stop();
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
            Vector3 position = new Vector3(transform.position.x, _groundOffset, transform.position.z);
            Quaternion rotation = Quaternion.Euler(0f, transform.eulerAngles.y, 0f);
            _telegraphTransform.SetPositionAndRotation(position, rotation);
            _fillTransform.SetPositionAndRotation(position + Vector3.up * _fillHeightOffset, rotation);

            SetRadius(_telegraphTransform, _radius);
            SetRadius(_fillTransform, 0f);
            SetAlpha(_telegraphRenderer, _outlineAlpha);
            SetAlpha(_fillRenderer, _fillAlpha);
            SetTelegraphVisible(true);

            float elapsed = 0f;
            while (elapsed < _telegraphTime)
            {
                elapsed += Time.deltaTime;
                // 채움이 범위에 꽉 차는 순간 첫 타격이 들어가므로, 남은 시간을 그대로 보여 주도록 선형으로 키운다.
                SetRadius(_fillTransform, Mathf.Lerp(0f, _radius, elapsed / _telegraphTime));
                yield return null;
            }
        }

        // 부채꼴 메시의 반지름이 1이라 스케일이 곧 반경이 된다.
        private static void SetRadius(Transform sector, float radius)
        {
            sector.localScale = new Vector3(radius, 1f, radius);
        }

        private void SetTelegraphVisible(bool visible)
        {
            _telegraphRenderer.enabled = visible;
            _fillRenderer.enabled = visible;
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

        private void SetAlpha(Renderer target, float alpha)
        {
            Color color = _telegraphColor;
            color.a = alpha;
            target.GetPropertyBlock(_block);
            _block.SetColor(ColorId, color);
            target.SetPropertyBlock(_block);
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
