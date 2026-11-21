using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using ElBosque.Cameras;
using ElBosque.Mission;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Revisión del vuelo de bienvenida de Valdara (VillageFlyover) sin entrar en Play, con la escena abierta:
    /// mapas de alturas de lo construido (para trazar el recorrido), comprobación del recorrido contra la geometría
    /// dibujada (todas las mallas visibles, no solo las colisiones: un dron no debe atravesar copas ni tejados) y
    /// fotogramas del vuelo con la cámara del juego, el cielo del vuelo y sin el telón del sendero (que en las
    /// cinemáticas está apagado). La prueba de verdad sigue siendo en Play, con la interfaz.
    /// </summary>
    public static class BienvenidaReview
    {
        const float Cell = 0.4f;
        static readonly Vector3 GridMin = new Vector3(-64f, -1.2f, -48f);
        static readonly Vector3Int GridSize = new Vector3Int(300, 90, 300);

        static int[] owner;
        static List<string> owners;

        /// <summary>Mallas visibles en vuelo: activas, encendidas y fuera del telón del sendero.</summary>
        static IEnumerable<MeshRenderer> Visible() => Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Exclude)
            .Where(r => r.enabled && !r.forceRenderingOff && r.GetComponent<MeshFilter>() != null && r.GetComponent<MeshFilter>().sharedMesh != null
                && !Path(r.transform).Contains("Telón de la aldea"));

        static string Path(Transform t) => t.parent == null ? t.name : Path(t.parent) + "/" + t.name;

        static int Index(int x, int y, int z) => (x * GridSize.y + y) * GridSize.z + z;

        /// <summary>Rejilla de ocupación de 0,4 m con lo dibujado (incluidos suelo y agua). Unos segundos.</summary>
        public static string BuildGrid()
        {
            owner = new int[GridSize.x * GridSize.y * GridSize.z];
            owners = new List<string> { "" };
            var cache = new Dictionary<Mesh, (Vector3[] v, int[] t)>();
            var bounds = new Bounds(GridMin + (Vector3)GridSize * (Cell / 2f), (Vector3)GridSize * Cell);
            int marked = 0, meshes = 0;
            foreach (MeshRenderer renderer in Visible())
            {
                if (!renderer.bounds.Intersects(bounds)) continue;
                Mesh mesh = renderer.GetComponent<MeshFilter>().sharedMesh;
                if (!cache.TryGetValue(mesh, out var data)) cache[mesh] = data = (mesh.vertices, mesh.triangles);
                Matrix4x4 m = renderer.localToWorldMatrix;
                int id = owners.Count;
                owners.Add(Path(renderer.transform));
                meshes++;
                var w = new Vector3[data.v.Length];
                for (int i = 0; i < w.Length; i++) w[i] = m.MultiplyPoint3x4(data.v[i]);
                for (int i = 0; i + 2 < data.t.Length; i += 3)
                {
                    Vector3 a = w[data.t[i]], b = w[data.t[i + 1]], c = w[data.t[i + 2]];
                    float longest = Mathf.Max((b - a).magnitude, (c - a).magnitude, (c - b).magnitude);
                    int n = Mathf.Clamp(Mathf.CeilToInt(longest / (Cell * 0.7f)), 1, 400);
                    for (int s = 0; s <= n; s++)
                        for (int r = 0; r <= n - s; r++)
                        {
                            Vector3 p = a + (b - a) * (s / (float)n) + (c - a) * (r / (float)n);
                            int x = Mathf.FloorToInt((p.x - GridMin.x) / Cell), y = Mathf.FloorToInt((p.y - GridMin.y) / Cell), z = Mathf.FloorToInt((p.z - GridMin.z) / Cell);
                            if (x < 0 || y < 0 || z < 0 || x >= GridSize.x || y >= GridSize.y || z >= GridSize.z) continue;
                            int k = Index(x, y, z);
                            if (owner[k] == 0) marked++;
                            owner[k] = id;
                        }
                }
            }
            return $"rejilla: {meshes} mallas, {marked} celdas ocupadas";
        }

        /// <summary>
        /// Mapas de planta (PGM, 0,4 m por píxel, norte arriba): altura máxima de lo dibujado sin contar suelo ni agua, y
        /// altura de lo más bajo de cada columna por encima de 1,2 m (los bajos de las copas). 10 niveles por metro.
        /// </summary>
        public static string HeightMaps(string folder)
        {
            if (owner == null) BuildGrid();
            Directory.CreateDirectory(folder);
            var ground = new HashSet<int>();
            for (int i = 0; i < owners.Count; i++)
                if (owners[i].EndsWith("/Suelo") || owners[i].Contains("Agua") || owners[i].Contains("Valdara_Suelo") || owners[i].EndsWith("Suelo del bosque")) ground.Add(i);
            byte[] top = new byte[GridSize.x * GridSize.z], low = new byte[GridSize.x * GridSize.z];
            for (int x = 0; x < GridSize.x; x++)
                for (int z = 0; z < GridSize.z; z++)
                {
                    int hi = -1, lo = -1;
                    for (int y = 0; y < GridSize.y; y++)
                    {
                        int o = owner[Index(x, y, z)];
                        if (o == 0 || ground.Contains(o)) continue;
                        hi = y;
                        float h = GridMin.y + (y + 0.5f) * Cell;
                        if (lo < 0 && h > 1.2f) lo = y;
                    }
                    int px = x, py = GridSize.z - 1 - z;
                    top[py * GridSize.x + px] = (byte)(hi < 0 ? 0 : Mathf.Clamp(Mathf.RoundToInt((GridMin.y + (hi + 1) * Cell) * 8f), 1, 255));
                    low[py * GridSize.x + px] = (byte)(lo < 0 ? 0 : Mathf.Clamp(Mathf.RoundToInt((GridMin.y + lo * Cell) * 8f), 1, 255));
                }
            WritePgm(System.IO.Path.Combine(folder, "alturas.pgm"), top);
            WritePgm(System.IO.Path.Combine(folder, "bajos.pgm"), low);
            var ids = string.Join("\n", ground.Select(i => owners[i]));
            return $"mapas en {folder}: {GridSize.x}×{GridSize.z} px, x {GridMin.x}…{GridMin.x + GridSize.x * Cell}, z {GridMin.z}…{GridMin.z + GridSize.z * Cell}; suelo: {ids}";
        }

        static void WritePgm(string path, byte[] pixels)
        {
            using var file = File.Create(path);
            byte[] header = Encoding.ASCII.GetBytes($"P5\n{GridSize.x} {GridSize.z}\n255\n");
            file.Write(header, 0, header.Length);
            file.Write(pixels, 0, pixels.Length);
        }

        /// <summary>Metros hasta lo dibujado más cercano (hasta <paramref name="reach"/>), y de qué es.</summary>
        static float Clearance(Vector3 p, float reach, out string what)
        {
            what = "";
            int cx = Mathf.FloorToInt((p.x - GridMin.x) / Cell), cy = Mathf.FloorToInt((p.y - GridMin.y) / Cell), cz = Mathf.FloorToInt((p.z - GridMin.z) / Cell);
            int r = Mathf.CeilToInt(reach / Cell);
            float best = reach;
            for (int x = cx - r; x <= cx + r; x++)
                for (int y = cy - r; y <= cy + r; y++)
                    for (int z = cz - r; z <= cz + r; z++)
                    {
                        if (x < 0 || y < 0 || z < 0 || x >= GridSize.x || y >= GridSize.y || z >= GridSize.z) continue;
                        int o = owner[Index(x, y, z)];
                        if (o == 0) continue;
                        Vector3 c = GridMin + new Vector3((x + 0.5f) * Cell, (y + 0.5f) * Cell, (z + 0.5f) * Cell);
                        float d = Mathf.Max(0f, Vector3.Distance(c, p) - Cell * 0.5f);
                        if (d < best)
                        {
                            best = d;
                            what = owners[o];
                        }
                    }
            return best;
        }

        /// <summary>Distancia a lo dibujado a lo largo de un segmento (para buscar huecos): «x,y,z:d» por paso.</summary>
        public static string Probe(Vector3 from, Vector3 to, int steps)
        {
            if (owner == null) BuildGrid();
            var sb = new StringBuilder();
            for (int i = 0; i <= steps; i++)
            {
                Vector3 p = Vector3.Lerp(from, to, i / (float)Mathf.Max(steps, 1));
                float d = Clearance(p, 3f, out string what);
                sb.Append($"{p.x:0.0},{p.y:0.0},{p.z:0.0}:{d:0.00}{(d < 3f ? " " + what.Substring(what.LastIndexOf('/') + 1) : "")} | ");
            }
            return sb.ToString();
        }

        static VillageFlyover Flyover() => Object.FindAnyObjectByType<VillageFlyover>();

        /// <summary>Foco de la isométrica al acabar: donde queda el gato, a la altura de su cuerpo.</summary>
        static Vector3 IsoFocus(VillageFlyover flyover) => flyover.Landing + new Vector3(0f, 0.45f, 0f);

        /// <summary>
        /// Recorre el vuelo cada 1/30 s y apunta la distancia mínima a lo dibujado (esfera de la cámara) por tramos de
        /// medio segundo, con lo que tiene más cerca; marca con «CHOCA» lo que queda a menos de <paramref name="radius"/>.
        /// </summary>
        public static string CheckFlight(string reportPath, float radius = 0.5f)
        {
            if (owner == null) BuildGrid();
            VillageFlyover flyover = Flyover();
            var sb = new StringBuilder();
            Vector3 focus = IsoFocus(flyover);
            float end = flyover.Seconds - flyover.SettleSeconds * 0.5f;
            int hits = 0;
            float worst = 99f;
            Vector3 last = flyover.Preview(0f, focus).pose.Position;
            float pathLength = 0f;
            for (float from = 0f; from < end; from += 0.5f)
            {
                float minimum = 99f, at = from;
                string what = "";
                Vector3 where = Vector3.zero;
                for (float t = from; t < Mathf.Min(from + 0.5f, end); t += 1f / 30f)
                {
                    Vector3 p = flyover.Preview(t, focus).pose.Position;
                    pathLength += Vector3.Distance(p, last);
                    last = p;
                    float d = Clearance(p, 3f, out string near);
                    if (d < minimum)
                    {
                        minimum = d;
                        what = near;
                        at = t;
                        where = p;
                    }
                }
                VillageFlyover.Frame f = flyover.Preview(at, focus);
                Vector3 ahead = flyover.Preview(at + 0.1f, focus).pose.Position;
                float speed = Vector3.Distance(ahead, f.pose.Position) / 0.1f;
                bool hit = minimum < radius;
                if (hit) hits++;
                worst = Mathf.Min(worst, minimum);
                sb.AppendLine($"{from,5:0.0}s  {(hit ? "CHOCA" : "     ")} {minimum,4:0.00} m a {at:0.00}s en {where.ToString("0.0")} {speed,4:0.0} m/s alabeo {f.roll,4:0.0}°  fov {f.pose.FieldOfView:0}  {what}");
            }
            string summary = $"vuelo de {flyover.Seconds:0.0} s, {pathLength:0} m; distancia mínima {worst:0.00} m; tramos que chocan (< {radius} m): {hits}";
            File.WriteAllText(reportPath, summary + "\n" + sb);
            return summary;
        }

        /// <summary>
        /// Fotogramas del vuelo (sin interfaz) cada <paramref name="step"/> s, con la cámara del juego, el cielo del vuelo
        /// y la mezcla final con la isométrica como en Play. Deja <c>f_000.png</c>… en <paramref name="folder"/>.
        /// </summary>
        public static string RenderFlight(string folder, float step = 0.5f, int width = 960, int height = 540, float from = 0f, float to = -1f)
        {
            VillageFlyover flyover = Flyover();
            CameraDirector director = Object.FindAnyObjectByType<CameraDirector>();
            Camera main = director.GetComponent<Camera>();
            Directory.CreateDirectory(folder);
            foreach (string old in Directory.GetFiles(folder, "f_*.png")) File.Delete(old);

            // La isométrica del final, con los valores del rig (en el editor no ha seguido al gato).
            var rig = new SerializedObject(main.GetComponent<CameraRigISO>());
            Quaternion isoRotation = Quaternion.Euler(rig.FindProperty("elevation").floatValue, rig.FindProperty("azimuth").floatValue, 0f);
            Vector3 focus = IsoFocus(flyover);
            var iso = new CameraPose
            {
                Focus = focus, Rotation = isoRotation, Position = focus - isoRotation * Vector3.forward * rig.FindProperty("distance").floatValue,
                Orthographic = true, OrthographicSize = rig.FindProperty("visibleHeight").floatValue * 0.5f,
            };

            var go = new GameObject("Vuelo (revisión)") { hideFlags = HideFlags.HideAndDontSave };
            var camera = go.AddComponent<Camera>();
            camera.CopyFrom(main);
            UniversalAdditionalCameraData data = camera.GetUniversalAdditionalCameraData();
            data.renderPostProcessing = main.GetUniversalAdditionalCameraData().renderPostProcessing;
            camera.farClipPlane = 400f;
            Material savedSky = RenderSettings.skybox;
            Material sky = flyover.SkyMaterial != null ? new Material(flyover.SkyMaterial) : null;
            Texture2D gradient = VillageFlyover.SkyGradient();
            if (sky != null)
            {
                sky.SetTexture("_MainTex", gradient);
                RenderSettings.skybox = sky;
                camera.clearFlags = CameraClearFlags.Skybox;
            }
            // En las cinemáticas el telón del sendero está apagado (VisibleInThirdPerson); el gato ya está en su sitio.
            GameObject veil = GameObject.Find("Mundo/Sendero/Telón de la aldea");
            veil?.SetActive(false);
            Transform cat = Object.FindAnyObjectByType<ElBosque.Player.CatMotor>().transform;
            Vector3 catPosition = cat.position;
            Quaternion catRotation = cat.rotation;
            cat.position = flyover.Landing;
            Shader.SetGlobalFloat("_ElBosqueOutlinePixels", 1.5f);
            var texture = new RenderTexture(width, height, 24) { antiAliasing = 1 };
            var image = new Texture2D(width, height, TextureFormat.RGB24, false);
            int frames = 0;
            float end = to > 0f ? to : flyover.Seconds;
            try
            {
                for (float t = from; t <= end + 1e-3f; t += step, frames++)
                {
                    VillageFlyover.Frame frame = flyover.Preview(Mathf.Min(t, flyover.Seconds - 1e-3f), focus);
                    CameraPose pose = frame.pose;
                    float roll = frame.roll, mix = 0f;
                    float settleFrom = flyover.Seconds - flyover.SettleSeconds;
                    if (t > settleFrom)
                    {
                        float s = Mathf.SmoothStep(0f, 1f, (t - settleFrom) / flyover.SettleSeconds);
                        pose = director.Blend(pose, 0f, iso, 1f, s, out mix);
                        roll = 0f;
                    }
                    camera.transform.SetPositionAndRotation(pose.Position, Quaternion.LookRotation(pose.Rotation * Vector3.forward, Vector3.up) * Quaternion.Euler(0f, 0f, roll));
                    camera.targetTexture = texture;
                    camera.aspect = width / (float)height;
                    if (mix >= 1f)
                    {
                        camera.ResetProjectionMatrix();
                        camera.orthographic = true;
                        camera.orthographicSize = pose.OrthographicSize;
                    }
                    else
                    {
                        camera.orthographic = false;
                        camera.fieldOfView = pose.FieldOfView;
                        camera.ResetProjectionMatrix();
                        if (mix > 0f)
                        {
                            float size = pose.OrthographicSize;
                            Matrix4x4 ortho = Matrix4x4.Ortho(-size * camera.aspect, size * camera.aspect, -size, size, camera.nearClipPlane, camera.farClipPlane);
                            Matrix4x4 perspective = Matrix4x4.Perspective(pose.FieldOfView, camera.aspect, camera.nearClipPlane, camera.farClipPlane);
                            var mixed = new Matrix4x4();
                            for (int i = 0; i < 16; i++) mixed[i] = Mathf.Lerp(perspective[i], ortho[i], mix);
                            camera.projectionMatrix = mixed;
                        }
                    }
                    camera.Render();
                    RenderTexture.active = texture;
                    image.ReadPixels(new Rect(0, 0, width, height), 0, 0);
                    image.Apply();
                    RenderTexture.active = null;
                    File.WriteAllBytes(System.IO.Path.Combine(folder, $"f_{frames:000}.png"), image.EncodeToPNG());
                }
            }
            finally
            {
                camera.targetTexture = null;
                texture.Release();
                Object.DestroyImmediate(image);
                Object.DestroyImmediate(go);
                RenderSettings.skybox = savedSky;
                if (sky != null) Object.DestroyImmediate(sky);
                Object.DestroyImmediate(gradient);
                veil?.SetActive(true);
                cat.SetPositionAndRotation(catPosition, catRotation);
            }
            return $"{frames} fotogramas en {folder}";
        }
    }
}
