using System.Collections;
using UnityEngine;

namespace BossRaid.Boss
{
    // 바닥 예고 하나(흐린 범위 + 차오르는 채움)를 그린다. 보스가 움직여도 예고가 따라가지 않도록 보스의 자식으로 두지 않는다.
    public class GroundTelegraph : MonoBehaviour
    {
        private enum Shape { Sector, Strip, Ring }

        private const float FullAngle = 360f;

        [SerializeField] private MeshRenderer _outlineRenderer;
        [SerializeField] private MeshRenderer _fillRenderer;
        [SerializeField] private Color _color = Color.red;
        [SerializeField, Range(0f, 1f)] private float _outlineAlpha = 0.2f;
        [SerializeField, Range(0f, 1f)] private float _fillAlpha = 0.6f;
        // 바닥과 겹쳐 깜빡이는 Z-fighting을 피하려고 살짝 띄운다.
        [SerializeField] private float _groundOffset = 0.02f;
        // 채움이 범위와 같은 높이면 서로 Z-fighting이 나서 조금 더 띄운다.
        [SerializeField] private float _fillHeightOffset = 0.01f;
        [SerializeField, Min(3)] private int _arcSegments = 48;

        // 기존 예고와 같은 머티리얼(Sprites/Default)을 쓰므로 같은 색상 속성을 쓴다.
        private static readonly int ColorId = Shader.PropertyToID("_Color");

        private Mesh _mesh;
        private MaterialPropertyBlock _block;
        private Shape _shape;
        private Vector3 _size;

        private void Awake()
        {
            _block = new MaterialPropertyBlock();
            _mesh = new Mesh { name = "GroundTelegraph" };
            _outlineRenderer.GetComponent<MeshFilter>().sharedMesh = _mesh;
            _fillRenderer.GetComponent<MeshFilter>().sharedMesh = _mesh;
            Hide();
        }

        private void OnDestroy()
        {
            if (_mesh != null) Destroy(_mesh);
        }

        public void ShowCircle(Vector3 center, float radius)
        {
            ShowSector(center, 0f, radius, FullAngle);
        }

        public void ShowSector(Vector3 origin, float yaw, float radius, float angle)
        {
            BuildSector(angle);
            _shape = Shape.Sector;
            _size = new Vector3(radius, 1f, radius);
            Place(origin, Quaternion.Euler(0f, yaw, 0f));
        }

        public void ShowStrip(Vector3 origin, Vector3 direction, float width, float length)
        {
            BuildStrip();
            _shape = Shape.Strip;
            _size = new Vector3(width, 1f, length);
            direction.y = 0f;
            Place(origin, Quaternion.LookRotation(direction));
        }

        // 퍼지는 충격파는 남은 시간을 보여 줄 필요가 없어, 흐린 범위 없이 현재 판정 범위만 진하게 그린다.
        public void ShowRing(Vector3 center, float radius, float width)
        {
            BuildRing(radius, width);
            _shape = Shape.Ring;
            _size = Vector3.one;
            Place(center, Quaternion.identity);
            _outlineRenderer.enabled = false;
            _fillRenderer.transform.localScale = _size;
        }

        // 대상을 따라다니는 예고는 모양을 다시 만들지 않고 위치만 옮긴다.
        public void MoveTo(Vector3 origin)
        {
            origin.y = _groundOffset;
            _outlineRenderer.transform.position = origin;
            _fillRenderer.transform.position = origin + Vector3.up * _fillHeightOffset;
        }

        public void SetFill(float t)
        {
            t = Mathf.Clamp01(t);
            // 부채꼴·원은 반경이, 띠는 길이가 차오른다.
            _fillRenderer.transform.localScale = _shape == Shape.Strip
                ? new Vector3(_size.x, 1f, _size.z * t)
                : new Vector3(_size.x * t, 1f, _size.z * t);
        }

        // 채움이 꽉 차는 순간이 타격이므로, 남은 시간을 그대로 보여 주도록 선형으로 채운다.
        public IEnumerator Fill(float duration)
        {
            float elapsed = 0f;
            while (elapsed < duration)
            {
                elapsed += Time.deltaTime;
                SetFill(elapsed / duration);
                yield return null;
            }
        }

        public void Hide()
        {
            _outlineRenderer.enabled = false;
            _fillRenderer.enabled = false;
        }

        private void Place(Vector3 origin, Quaternion rotation)
        {
            origin.y = _groundOffset;
            _outlineRenderer.transform.SetPositionAndRotation(origin, rotation);
            _fillRenderer.transform.SetPositionAndRotation(origin + Vector3.up * _fillHeightOffset, rotation);
            _outlineRenderer.transform.localScale = _size;
            SetFill(0f);
            SetAlpha(_outlineRenderer, _outlineAlpha);
            SetAlpha(_fillRenderer, _fillAlpha);
            _outlineRenderer.enabled = true;
            _fillRenderer.enabled = true;
        }

        private void SetAlpha(Renderer target, float alpha)
        {
            Color color = _color;
            color.a = alpha;
            target.GetPropertyBlock(_block);
            _block.SetColor(ColorId, color);
            target.SetPropertyBlock(_block);
        }

        // 반지름 1로 만들어 두면 스케일이 곧 반경이 된다.
        private void BuildSector(float angle)
        {
            Vector3[] vertices = new Vector3[_arcSegments + 2];
            int[] triangles = new int[_arcSegments * 3];
            for (int i = 0; i <= _arcSegments; i++) vertices[i + 1] = ArcDirection(angle, i);
            for (int i = 0; i < _arcSegments; i++)
            {
                triangles[i * 3] = 0;
                triangles[i * 3 + 1] = i + 1;
                triangles[i * 3 + 2] = i + 2;
            }
            Apply(vertices, triangles);
        }

        // 시작점이 원점이라 길이 스케일을 바꿔도 보스 쪽 끝이 고정된다.
        private void BuildStrip()
        {
            Apply(
                new[] { new Vector3(-0.5f, 0f, 0f), new Vector3(-0.5f, 0f, 1f), new Vector3(0.5f, 0f, 1f), new Vector3(0.5f, 0f, 0f) },
                new[] { 0, 1, 2, 0, 2, 3 });
        }

        // 두께는 일정해야 해서 스케일 대신 반경에 맞춰 정점을 다시 만든다.
        private void BuildRing(float radius, float width)
        {
            float inner = Mathf.Max(0f, radius - width * 0.5f);
            float outer = radius + width * 0.5f;
            Vector3[] vertices = new Vector3[(_arcSegments + 1) * 2];
            int[] triangles = new int[_arcSegments * 6];
            for (int i = 0; i <= _arcSegments; i++)
            {
                Vector3 direction = ArcDirection(FullAngle, i);
                vertices[i * 2] = direction * inner;
                vertices[i * 2 + 1] = direction * outer;
            }
            for (int i = 0; i < _arcSegments; i++)
            {
                int v = i * 2;
                int t = i * 6;
                triangles[t] = v;
                triangles[t + 1] = v + 1;
                triangles[t + 2] = v + 3;
                triangles[t + 3] = v;
                triangles[t + 4] = v + 3;
                triangles[t + 5] = v + 2;
            }
            Apply(vertices, triangles);
        }

        private Vector3 ArcDirection(float angle, int index)
        {
            float half = angle * 0.5f * Mathf.Deg2Rad;
            float a = Mathf.Lerp(-half, half, (float)index / _arcSegments);
            return new Vector3(Mathf.Sin(a), 0f, Mathf.Cos(a));
        }

        private void Apply(Vector3[] vertices, int[] triangles)
        {
            _mesh.Clear();
            _mesh.vertices = vertices;
            _mesh.triangles = triangles;
            _mesh.RecalculateBounds();
        }
    }
}
