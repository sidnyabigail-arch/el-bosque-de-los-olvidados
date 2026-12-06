using System.Collections.Generic;
using UnityEngine;
using ElBosque.Rendering;
using ElBosque.Combat;
using UnityEngine.SceneManagement;

namespace ElBosque.Cameras
{
    [RequireComponent(typeof(Camera))]
    public sealed class OcclusionFader : MonoBehaviour
    {
        [SerializeField] Transform target;
        [SerializeField] EncounterController encounter;
        [SerializeField] Transform opponent;
        [SerializeField] Vector3 targetOffset = new(0f, .45f, 0f);
        [SerializeField] float cameraClearance = .3f;
        [SerializeField] float orthographicRange = 60f;
        [SerializeField] LayerMask occlusionMask = ~0;
        // El procesador de compilación adjunta geometría de consulta solo para las
        // mallas que el Player descargará de RAM tras subir el dibujo a la GPU.
        [SerializeField, HideInInspector] Mesh[] drawMeshes = System.Array.Empty<Mesh>();
        [SerializeField, HideInInspector] Mesh[] queryMeshes = System.Array.Empty<Mesh>();
        readonly Dictionary<Mesh, MeshCollider> shapes = new();
        readonly Dictionary<Mesh, Mesh> buildMeshes = new();
        Scene queryScene;
        Camera cam;
        readonly Ray[] rays = new Ray[17];
        readonly float[] lengths = new float[17];
        readonly Ray[] opponentRays = new Ray[17];
        readonly float[] opponentLengths = new float[17];
        // Solo hojas pegadas a la lente del sendero. El resto del dosel sigue en silueta.
        static readonly Vector2[] bordeSuperior = { new(.5f,.84f), new(.30f,.83f), new(.70f,.83f) };
        readonly Ray[] rayosDeCopa = new Ray[bordeSuperior.Length];
        readonly float[] largoDeCopa = { 1.35f, 1.35f, 1.35f };
        static readonly Vector2[] samples = {
            Vector2.zero, new(0,.34f), new(0,-.34f), new(-.20f,0), new(.20f,0),
            new(-.14f,.23f), new(.14f,.23f), new(-.14f,-.23f), new(.14f,-.23f),
            new(-.09f,.12f), new(.09f,.12f), new(-.09f,-.12f), new(.09f,-.12f),
            new(-.19f,.12f), new(.19f,.12f), new(-.19f,-.12f), new(.19f,-.12f)
        };

        void Awake()
        {
            cam = GetComponent<Camera>();
            for (int i = 0; i < drawMeshes.Length && i < queryMeshes.Length; i++)
                buildMeshes[drawMeshes[i]] = queryMeshes[i];
        }

#if UNITY_EDITOR
        public void ConfigureBuildGeometry(Mesh[] originals, Mesh[] geometry)
        {
            drawMeshes = originals;
            queryMeshes = geometry;
        }
#endif
        void Start()
        {
            // El registro de los grupos ya está completo. Cada malla compartida se cuece una
            // sola vez durante la carga, antes de la primera consulta de la cámara.
            foreach (var group in IsoOccluder.Groups) group.Prewarm(this);
        }

        void LateUpdate()
        {
            GhostFeature.SelectFor(cam);
            GhostFeature.Advance(Time.deltaTime);
        }

        // Una sola forma cocida por malla, a escala unidad. No pertenece al mundo
        // de juego: no bloquea el paso ni aparece en consultas de interacción.
        // MeshCollider usa sus opciones de importación por defecto, sin leer vértices desde C#.
        internal MeshCollider Shape(Mesh mesh)
        {
            if (shapes.TryGetValue(mesh, out var shape)) return shape;
            if (!queryScene.IsValid())
                queryScene = SceneManager.CreateScene("Sondas de cámara " + GetEntityId(), new CreateSceneParameters(LocalPhysicsMode.Physics3D));
            var probe = new GameObject(mesh.name);
            SceneManager.MoveGameObjectToScene(probe, queryScene);
            shape = probe.AddComponent<MeshCollider>();
            shape.sharedMesh = buildMeshes.TryGetValue(mesh, out var cooked) ? cooked : mesh;
            shapes.Add(mesh, shape);
            return shape;
        }

        public void Tick(bool active, bool despejarCopa = false)
        {
            active &= isActiveAndEnabled && target != null && GhostFeature.Quality != GhostFeature.QualityLevel.Off;
            int sampleCount = GhostFeature.SampleCount;
            bool seeOpponent = active && encounter && opponent && encounter.isActiveAndEnabled &&
                (encounter.Current == EncounterController.State.Preparing || encounter.Current == EncounterController.State.Active);
            if (active) SampleTarget(target.position + targetOffset, rays, lengths, sampleCount);
            if (seeOpponent) SampleTarget(opponent.position + targetOffset, opponentRays, opponentLengths, sampleCount);
            despejarCopa &= active;
            if (despejarCopa)
                for (int i = 0; i < rayosDeCopa.Length; i++)
                    rayosDeCopa[i] = cam.ViewportPointToRay(bordeSuperior[i]);
            var groups = IsoOccluder.Groups;
            for (int i = 0; i < groups.Count; i++)
            {
                var g = groups[i];
                var parts = IsoOccluder.Part.None;
                if (active && g.MightCover(rays[0], lengths[0]))
                    parts = g.Coverage(this, rays, lengths, occlusionMask, sampleCount);
                if (despejarCopa && g.HasCrown && (parts & IsoOccluder.Part.Crown) == 0 &&
                    g.MightCover(rayosDeCopa[0], largoDeCopa[0]))
                {
                    parts |= g.Coverage(this, rayosDeCopa, largoDeCopa, occlusionMask, rayosDeCopa.Length)
                        & IsoOccluder.Part.Crown;
                }
                var opponentParts = IsoOccluder.Part.None;
                if (seeOpponent && g.MightCover(opponentRays[0], opponentLengths[0]))
                    opponentParts = g.Coverage(this, opponentRays, opponentLengths, occlusionMask, sampleCount);
                g.Detected(parts | opponentParts, opponentParts);
            }
        }

        void SampleTarget(Vector3 center, Ray[] result, float[] distances, int sampleCount)
        {
            var right = transform.right;
            bool ortho = cam.orthographic;
            var toCamera = -transform.forward;
            var pos = transform.position;
            for (int i = 0; i < sampleCount; i++)
            {
                var end = center + right * samples[i].x + Vector3.up * samples[i].y;
                var start = ortho ? end + toCamera * Mathf.Min(orthographicRange, Mathf.Max(0,Vector3.Dot(pos-end,toCamera)-cam.nearClipPlane)) : pos;
                var delta = end-start;
                float length = delta.magnitude;
                var direction = delta / Mathf.Max(length, .0001f);
                float near = ortho ? 0f : cameraClearance;
                result[i] = new Ray(start + direction * near, direction);
                distances[i] = Mathf.Max(0, length - near - .02f);
            }
        }

        void OnDisable()
        {
            // Al apagar este componente deja de haber LateUpdate que restituya los materiales.
            foreach (var group in IsoOccluder.Groups) group.Detected(IsoOccluder.Part.None);
            foreach (var group in IsoOccluder.Groups) group.EndFade();
        }

        void OnDestroy()
        {
            if (queryScene.IsValid() && queryScene.isLoaded && SceneManager.sceneCount > 1)
                SceneManager.UnloadSceneAsync(queryScene);
            shapes.Clear();
        }
    }
}
