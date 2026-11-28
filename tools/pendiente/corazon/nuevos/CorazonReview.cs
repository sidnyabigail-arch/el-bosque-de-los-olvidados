using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Vistas de revisión del Corazón Blanco. «Concepto» reproduce la cámara de la pintura
    /// (Art/Regions/conceptos-v1/07-corazon-blanco-v2.png): mira al norte en horizontal desde (−0,17, 53,03, −144,16) con el
    /// encuadre desplazado bajo el horizonte; la focal, el horizonte y la altura están en SandboxBuilder.Corazon.cs (CFocal,
    /// CHorizon, CCamHeight), junto a CPx, que pasa un píxel de la pintura a un punto del mundo. «ISO» es la cámara del juego
    /// alejada hasta ver la región entera. No tocan la cámara de juego.
    ///
    /// <see cref="CaptureCameraCheck"/> es la comprobación de la cámara en Unity (fase 2 de la skill): pone los hitos del
    /// plano como volúmenes simples (los mismos que Art/CorazonBlanco/region/comprobacion_camara.py en Blender), los captura
    /// solos con la cámara de la pintura y los quita sin guardar nada.
    /// </summary>
    public static class CorazonReview
    {
        const string ConceptOutput = "../Art/CorazonBlanco/region/unity-vista-concepto.png";
        const string IsoOutput = "../Art/CorazonBlanco/region/unity-vista-iso.png";
        const float Focal = SandboxBuilder.CFocal, Horizon = SandboxBuilder.CHorizon, ConceptWidth = SandboxBuilder.CConceptWidth, ConceptHeight = SandboxBuilder.CConceptHeight;
        // Capa libre (sin nombre en TagManager) para la comprobación de la cámara.
        const int CheckLayer = 30;

        [MenuItem("El Bosque/Corazón Blanco: capturar vista del concepto")]
        public static void CaptureConcept() => Capture(ConceptOutput, 1536, 1024, concept: true);

        [MenuItem("El Bosque/Corazón Blanco: capturar vista ISO completa")]
        public static void CaptureIso() => Capture(IsoOutput, 1920, 1600, concept: false, isoHeight: 58f, isoFocus: new Vector3(0f, 0f, -8f));

        [MenuItem("El Bosque/Corazón Blanco: mirar la región en la vista de escena")]
        public static void FrameSceneView()
        {
            SceneView view = SceneView.lastActiveSceneView;
            if (view == null) return;
            view.orthographic = false;
            view.LookAt(new Vector3(0f, 1f, -4f), Quaternion.Euler(35f, 0f, 0f), 40f);
            view.Repaint();
        }

        /// <param name="crop">Recorte en píxeles del concepto (x, y, ancho, alto) para ver una zona ampliada (zonas.sh).</param>
        public static string Capture(string path, int width, int height, bool concept, Rect? crop = null, float isoHeight = 46f, Vector3? isoFocus = null)
        {
            GameObject go = GameObject.Find("Mundo/Vista de revisión");
            if (go == null) return "Abre el Corazón Blanco: falta la «Vista de revisión»";
            var camera = go.GetComponent<Camera>();
            Vector3 savedPosition = go.transform.position;
            Quaternion savedRotation = go.transform.rotation;
            bool savedOrtho = camera.orthographic;
            float savedSize = camera.orthographicSize;

            if (concept) SetConceptProjection(go, camera, crop);
            else
            {
                Vector3 focus = isoFocus ?? new Vector3(0f, 0f, -6f);
                Quaternion rotation = Quaternion.Euler(35f, 0f, 0f);
                go.transform.SetPositionAndRotation(focus - rotation * Vector3.forward * 140f, rotation);
                camera.orthographic = true;
                camera.orthographicSize = isoHeight / 2f;
            }

            // Contorno fino del juego y sombras hasta el fondo de la región.
            Shader.SetGlobalFloat("_ElBosqueOutlinePixels", Mathf.Max(1f, 1.5f * height / 1080f));
            var pipeline = GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;
            float savedShadows = pipeline != null ? pipeline.shadowDistance : 0f;
            if (pipeline != null) pipeline.shadowDistance = 240f;

            // En edición las partículas no corren solas: se adelantan unos segundos para que salgan los halos.
            foreach (ParticleSystem particles in Object.FindObjectsByType<ParticleSystem>(FindObjectsInactive.Exclude))
                particles.Simulate(6f, false, true);

            Texture2D image = Render(camera, width, height);

            if (pipeline != null) pipeline.shadowDistance = savedShadows;
            camera.ResetProjectionMatrix();
            camera.orthographic = savedOrtho;
            camera.orthographicSize = savedSize;
            go.transform.SetPositionAndRotation(savedPosition, savedRotation);
            return Save(image, path);
        }

        /// <summary>La proyección de la pintura (la de JardinReview): mira al norte en horizontal y desplaza el encuadre.</summary>
        static void SetConceptProjection(GameObject go, Camera camera, Rect? crop)
        {
            go.transform.SetPositionAndRotation(SandboxBuilder.CorazonReviewPosition, Quaternion.identity);
            camera.orthographic = false;
            Rect area = crop ?? new Rect(0f, 0f, ConceptWidth, ConceptHeight);
            float n = camera.nearClipPlane, f = camera.farClipPlane;
            float left = (area.xMin - ConceptWidth / 2f) / Focal * n, right = (area.xMax - ConceptWidth / 2f) / Focal * n;
            float top = -(area.yMin - Horizon) / Focal * n, bottom = -(area.yMax - Horizon) / Focal * n;
            camera.projectionMatrix = Matrix4x4.Frustum(left, right, bottom, top, n, f);
        }

        static Texture2D Render(Camera camera, int width, int height)
        {
            var target = new RenderTexture(width, height, 24) { antiAliasing = 1 };
            camera.targetTexture = target;
            camera.Render();
            camera.targetTexture = null;
            RenderTexture.active = target;
            var image = new Texture2D(width, height, TextureFormat.RGB24, false);
            image.ReadPixels(new Rect(0, 0, width, height), 0, 0);
            image.Apply();
            RenderTexture.active = null;
            target.Release();
            return image;
        }

        static string Save(Texture2D image, string path)
        {
            string full = Path.GetFullPath(Path.IsPathRooted(path) ? path : Path.Combine(Application.dataPath, "..", path));
            Directory.CreateDirectory(Path.GetDirectoryName(full));
            File.WriteAllBytes(full, image.EncodeToPNG());
            Object.DestroyImmediate(image);
            return full;
        }

        // ---------- Comprobación de la cámara en Unity ----------

        /// <summary>
        /// Los hitos del plano como volúmenes (anillo de r 10,05 por arcos con sus pilares y faroles, las cuatro gradas del
        /// sello, las cuatro zonas seguras con sus faroles, los tres nichos con su escalera, el tronco y la envolvente de la
        /// copa, los conductos, el arco con sus postes, el refugio del este, el campanario, el pedestal, las ruinas, las figuras
        /// pintadas, los caminos, el arroyo y seis cajas de 1 m), capturados solos con la cámara de la pintura sobre magenta.
        /// La imagen se superpone luego a la pintura (tools: magick). No guarda nada en la escena.
        /// </summary>
        public static string CaptureCameraCheck(string path)
        {
            GameObject go = GameObject.Find("Mundo/Vista de revisión");
            if (go == null) return "Abre el Corazón Blanco: falta la «Vista de revisión»";
            var scene = EditorSceneManager.GetActiveScene();
            bool wasDirty = scene.isDirty;
            var camera = go.GetComponent<Camera>();
            int savedMask = camera.cullingMask;
            Color savedBackground = camera.backgroundColor;
            var data = camera.GetUniversalAdditionalCameraData();
            bool savedPost = data.renderPostProcessing;
            var root = new GameObject("Comprobación de la cámara (temporal)") { hideFlags = HideFlags.DontSave };
            var temporary = new List<Object>();
            try
            {
                BuildCheckVolumes(root.transform, temporary);
                foreach (Transform t in root.GetComponentsInChildren<Transform>(true))
                {
                    t.gameObject.layer = CheckLayer;
                    t.gameObject.hideFlags = HideFlags.DontSave;
                }
                camera.cullingMask = 1 << CheckLayer;
                camera.backgroundColor = new Color(1f, 0f, 1f);
                data.renderPostProcessing = false;
                SetConceptProjection(go, camera, null);
                Texture2D image = Render(camera, (int)ConceptWidth, (int)ConceptHeight);
                camera.ResetProjectionMatrix();
                return Save(image, path);
            }
            finally
            {
                camera.cullingMask = savedMask;
                camera.backgroundColor = savedBackground;
                data.renderPostProcessing = savedPost;
                Object.DestroyImmediate(root);
                foreach (Object o in temporary) Object.DestroyImmediate(o);
                // La escena queda como estaba: si estos objetos temporales la marcaron como cambiada, se vuelve a guardar igual.
                if (!wasDirty && scene.isDirty && scene.path.EndsWith("/CorazonBlanco.unity")) EditorSceneManager.SaveScene(scene);
            }
        }

        static void BuildCheckVolumes(Transform root, List<Object> temporary)
        {
            var colors = new Dictionary<string, Color>
            {
                ["muro"] = new Color(0.62f, 0.55f, 0.62f), ["pilar"] = new Color(0.75f, 0.7f, 0.76f), ["farol"] = new Color(1f, 0.65f, 0.15f),
                ["sello"] = new Color(0.85f, 0.8f, 0.7f), ["zona"] = new Color(0.95f, 0.9f, 0.75f), ["nicho"] = new Color(0.55f, 0.45f, 0.4f),
                ["arbol"] = new Color(0.92f, 0.88f, 0.95f), ["copa"] = new Color(1f, 0.85f, 0.95f), ["arco"] = new Color(0.45f, 0.35f, 0.38f),
                ["figura"] = new Color(0.12f, 0.12f, 0.12f), ["refugio"] = new Color(0.6f, 0.5f, 0.45f), ["camino"] = new Color(0.85f, 0.7f, 0.65f),
                ["agua"] = new Color(0.2f, 0.5f, 0.9f), ["conducto"] = new Color(0.55f, 0.15f, 0.85f), ["caja"] = new Color(0.1f, 0.9f, 0.3f),
            };
            var cache = new Dictionary<string, Material>();
            Material Mat(string key)
            {
                if (cache.TryGetValue(key, out Material known)) return known;
                var m = new Material(Shader.Find("ElBosque/Dibujo")) { hideFlags = HideFlags.DontSave };
                m.SetColor("_BaseColor", colors[key]);
                m.SetColor("_ShadeColor", new Color(0.55f, 0.55f, 0.6f));
                temporary.Add(m);
                return cache[key] = m;
            }
            void Add(string name, Mesh mesh, string key)
            {
                var go = new GameObject(name) { hideFlags = HideFlags.DontSave };
                go.transform.SetParent(root, false);
                mesh.hideFlags = HideFlags.DontSave;
                temporary.Add(mesh);
                go.AddComponent<MeshFilter>().sharedMesh = mesh;
                go.AddComponent<MeshRenderer>().sharedMaterial = Mat(key);
            }
            // Caja con el centro de la base en (x, y, z), tamaño (ancho, alto, fondo) y giro.
            void Box(string name, Vector3 baseCenter, Vector3 size, string key, float yaw = 0f)
            {
                var m = new CheckMesh();
                Quaternion q = Quaternion.Euler(0f, yaw, 0f);
                var c = new Vector3[8];
                for (int i = 0; i < 8; i++)
                    c[i] = baseCenter + q * new Vector3(((i & 1) == 0 ? -0.5f : 0.5f) * size.x, ((i & 2) == 0 ? 0f : 1f) * size.y, ((i & 4) == 0 ? -0.5f : 0.5f) * size.z);
                m.Quad(c[2], c[3], c[7], c[6], Vector3.up);
                m.Quad(c[0], c[1], c[5], c[4], Vector3.down);
                m.Quad(c[0], c[1], c[3], c[2], q * Vector3.back);
                m.Quad(c[4], c[5], c[7], c[6], q * Vector3.forward);
                m.Quad(c[0], c[4], c[6], c[2], q * Vector3.left);
                m.Quad(c[1], c[5], c[7], c[3], q * Vector3.right);
                Add(name, m.ToMesh(name), key);
            }
            void Cylinder(string name, float cx, float cz, float r, float y0, float y1, string key, int sides = 96, float rIn = 0f, float a0 = 0f, float a1 = 360f)
            {
                var m = new CheckMesh();
                bool closed = a1 - a0 >= 359.9f;
                int n = Mathf.Max(3, Mathf.CeilToInt(sides * (a1 - a0) / 360f));
                Vector3 P(float rr, float deg, float y) => new Vector3(cx + rr * Mathf.Sin(deg * Mathf.Deg2Rad), y, cz + rr * Mathf.Cos(deg * Mathf.Deg2Rad));
                Vector3 center = new Vector3(cx, 0f, cz);
                for (int i = 0; i < n; i++)
                {
                    float u = Mathf.Lerp(a0, a1, i / (float)n), v = Mathf.Lerp(a0, a1, (i + 1) / (float)n);
                    Vector3 radial = P(1f, (u + v) / 2f, 0f) - center;
                    m.Quad(P(r, u, y0), P(r, v, y0), P(r, v, y1), P(r, u, y1), radial);
                    if (rIn > 0f)
                    {
                        m.Quad(P(rIn, u, y0), P(rIn, v, y0), P(rIn, v, y1), P(rIn, u, y1), -radial);
                        m.Quad(P(rIn, u, y1), P(r, u, y1), P(r, v, y1), P(rIn, v, y1), Vector3.up);
                    }
                    else m.Tri(new Vector3(cx, y1, cz), P(r, u, y1), P(r, v, y1), Vector3.up);
                }
                if (!closed && rIn > 0f)
                {
                    m.Quad(P(rIn, a0, y0), P(r, a0, y0), P(r, a0, y1), P(rIn, a0, y1), P(1f, a0 - 90f, 0f) - center);
                    m.Quad(P(rIn, a1, y0), P(r, a1, y0), P(r, a1, y1), P(rIn, a1, y1), P(1f, a1 + 90f, 0f) - center);
                }
                Add(name, m.ToMesh(name), key);
            }
            void Ribbon(string name, IList<Vector3> points, float width, string key, float thick = 0.03f)
            {
                var m = new CheckMesh();
                for (int i = 0; i < points.Count - 1; i++)
                {
                    Vector3 a = points[i], b = points[i + 1];
                    Vector3 t = new Vector3(b.x - a.x, 0f, b.z - a.z).normalized, n = new Vector3(-t.z, 0f, t.x) * (width / 2f);
                    Vector3 up = Vector3.up * thick;
                    m.Quad(a + n + up, b + n + up, b - n + up, a - n + up, Vector3.up);
                }
                Add(name, m.ToMesh(name), key);
            }

            // Anillo: muro por arcos (de −0,40 a +0,35, entre r 9,50 y 10,05), con la entrada y los huecos de los nichos.
            int k = 0;
            foreach (var (a, b, _, _) in SandboxBuilder.CorazonWallArcs())
                Cylinder($"Muro {++k}", 0f, 0f, SandboxBuilder.CAnilloFuera, SandboxBuilder.CFuera, SandboxBuilder.CPretil, "muro", 360, SandboxBuilder.CAnilloDentro, a, b);
            foreach (var (name, rumbo) in SandboxBuilder.CPilares)
            {
                Vector3 p = SandboxBuilder.CPolar(rumbo, SandboxBuilder.CAnilloEje);
                Box(name, new Vector3(p.x, SandboxBuilder.CFuera, p.z), new Vector3(0.62f, 0.6f - SandboxBuilder.CFuera, 0.62f), "pilar", rumbo - 180f);
                Box(name + " farol", new Vector3(p.x, 0.6f, p.z), new Vector3(0.32f, 0.5f, 0.32f), "farol", rumbo - 180f);
            }
            // Sello: cuatro niveles (0,20 de alto cada uno, hasta su cara de arriba).
            foreach (var (name, _, cx, cz, r, top) in SandboxBuilder.CSello)
                Cylinder(name, cx, cz, r, top - 0.2f, top, "sello");
            // Zonas seguras y sus faroles.
            for (int i = 0; i < SandboxBuilder.CZonas.Length; i++)
            {
                Vector3 c = SandboxBuilder.CZonaCentro(i);
                Cylinder("Zona " + SandboxBuilder.CZonas[i].name, c.x, c.z, 0.75f, 0f, SandboxBuilder.CZonaAlto, "zona");
                foreach (float dx in new[] { -0.72f, 0.72f })
                    foreach (float dz in new[] { -0.72f, 0.72f })
                        Box("Farol de zona", new Vector3(c.x + dx, 0f, c.z + dz), new Vector3(0.3f, 0.6f, 0.3f), "farol");
            }
            // Nichos: cuerpo y escalera.
            for (int i = 0; i < SandboxBuilder.CNichos.Length; i++)
            {
                var n = SandboxBuilder.CNichos[i];
                Vector3 o = SandboxBuilder.CNichoOrigen(i);
                Box(n.name, new Vector3(o.x, n.h, o.z), new Vector3(2.2f, i == 0 ? 2.9f : 2.6f, 2.0f), "nicho", n.giro);
                Vector3 foot = SandboxBuilder.CPx(n.px, n.py, n.h);
                Vector3 back = new Vector3(Mathf.Sin(n.giro * Mathf.Deg2Rad), 0f, Mathf.Cos(n.giro * Mathf.Deg2Rad));
                Box(n.name + " escalera", foot + back * 0.3f, new Vector3(1.6f, 0.36f, 0.6f), "sello", n.giro);
            }
            // Árbol: tronco y envolvente de la copa medida en la pintura (parasol de 19,2 × 13 m entre 3,0 y 9,6 m).
            Vector3 trunk = SandboxBuilder.CPx(775f, 401f, 0f);
            Cylinder("Tronco", trunk.x, trunk.z, 2.2f, 0f, 4f, "arbol", 32);
            var crown = new CheckMesh();
            const int rings = 16, segments = 32;
            Vector3 S(int j, int i)
            {
                float phi = Mathf.PI * j / rings, theta = 2f * Mathf.PI * i / segments;
                return new Vector3(trunk.x + 9.6f * Mathf.Sin(phi) * Mathf.Sin(theta), 6.3f + 3.3f * Mathf.Cos(phi), trunk.z + 6.5f * Mathf.Sin(phi) * Mathf.Cos(theta));
            }
            Vector3 crownCenter = new Vector3(trunk.x, 6.3f, trunk.z);
            for (int j = 0; j < rings; j++)
                for (int i = 0; i < segments; i++)
                    crown.Quad(S(j, i), S(j, i + 1), S(j + 1, i + 1), S(j + 1, i), (S(j, i) + S(j + 1, i + 1)) / 2f - crownCenter);
            Add("Copa (envolvente)", crown.ToMesh("Copa"), "copa");
            // Conductos (cintas de 0,5 m de ancho a 0,25).
            foreach (var (name, pixels) in SandboxBuilder.CConductos)
            {
                List<Vector3> line = SandboxBuilder.CPixelLine(pixels, SandboxBuilder.CConductoAlto);
                for (int i = 0; i < line.Count; i++) line[i] = new Vector3(line[i].x, 0f, line[i].z);
                Ribbon(name, line, 0.5f, "conducto", 0.25f);
            }
            // Fuera: arco (dos patas y la copa de raíces), postes con farol, figuras pintadas, refugio, pedestal, ruinas y concha.
            Vector3 arch = SandboxBuilder.CPx(757f, 815f, SandboxBuilder.CFuera);
            foreach (int s in new[] { -1, 1 })
                Box("Arco pata", arch + Vector3.right * (s * 2.05f), new Vector3(1.1f, 3f, 1.2f), "arco");
            Box("Arco copa", arch + Vector3.up * 2.9f, new Vector3(5.2f, 1.4f, 1.2f), "arco");
            foreach (var (name, piece, px, py, h, giro) in SandboxBuilder.CSitios)
            {
                if (piece != "Poste_Farol_Arco") continue;
                Vector3 p = SandboxBuilder.CPx(px, py, h);
                Box(name, p, new Vector3(0.45f, 1.1f, 0.45f), "pilar");
                Box(name + " farol", p + Vector3.up * 1.1f, new Vector3(0.4f, 0.7f, 0.4f), "farol");
            }
            (string name, float px, float py, float h, string key, Vector3 size, float yaw)[] figures =
            {
                ("Gato pintado (1,36 m)", 765f, 887f, SandboxBuilder.CFuera, "figura", new Vector3(0.5f, 1.36f, 0.35f), 0f),
                ("Nara pintada (1,31 m)", 335f, 708f, SandboxBuilder.CFuera, "figura", new Vector3(0.55f, 1.31f, 0.4f), 0f),
                ("Conservador (3,5 m)", 815f, 440f, 0.3f, "figura", new Vector3(1.6f, 3.5f, 1f), 0f),
                ("Refugio este", 1075f, 700f, SandboxBuilder.CFuera, "refugio", new Vector3(2.7f, 1.9f, 2.4f), -10f),
                ("Pedestal campana", 385f, 718f, SandboxBuilder.CFuera, "pilar", new Vector3(0.6f, 1.25f, 0.6f), -30f),
                ("Ruina oeste", 410f, 845f, -1.9f, "muro", new Vector3(2.4f, 2.2f, 0.8f), 10f),
                ("Ruina este", 1110f, 815f, SandboxBuilder.CFuera, "muro", new Vector3(2.4f, 1.8f, 0.8f), 10f),
            };
            foreach (var (name, px, py, h, key, size, yaw) in figures)
            {
                Vector3 p = SandboxBuilder.CPx(px, py, h);
                // El píxel del refugio es el de su frente; la caja va por su centro.
                if (name.StartsWith("Refugio")) p += Quaternion.Euler(0f, yaw, 0f) * new Vector3(0f, 0f, 1.2f);
                Box(name, p, size, key, yaw);
            }
            Vector3 shell = SandboxBuilder.CPx(335f, 700f, SandboxBuilder.CFuera);
            Cylinder("Concha de Nara", shell.x, shell.z, 2.6f, SandboxBuilder.CFuera, SandboxBuilder.CFuera + 2.9f, "refugio", 48, 2.3f, 240f, 420f);
            // Caminos (cintas de 1,6 m) y arroyo (1,2 m).
            Ribbon("Camino de entrada", SandboxBuilder.CPixelLine(SandboxBuilder.CCaminoEntrada, SandboxBuilder.CFuera), 1.6f, "camino");
            Ribbon("Sendero del este, alto", SandboxBuilder.CPixelLine(SandboxBuilder.CSenderoEsteAlto, 0f), 1.6f, "camino");
            Ribbon("Sendero del este, bajo", SandboxBuilder.CPixelLine(SandboxBuilder.CSenderoEsteBajo, SandboxBuilder.CFuera), 1.6f, "camino");
            var water = new List<Vector3>();
            for (int i = 0; i < SandboxBuilder.CArroyoPintado.Length; i += 3)
                water.Add(SandboxBuilder.CPx(SandboxBuilder.CArroyoPintado[i], SandboxBuilder.CArroyoPintado[i + 1], SandboxBuilder.CArroyoPintado[i + 2]));
            Ribbon("Arroyo", water, 1.2f, "agua");
            // Cajas de 1 m en puntos del suelo de fuera.
            foreach (var (px, py) in new[] { (640f, 760f), (880f, 760f), (600f, 980f), (980f, 990f), (1300f, 900f), (200f, 960f) })
                Box($"Caja de 1 m ({px:0},{py:0})", SandboxBuilder.CPx(px, py, SandboxBuilder.CFuera), Vector3.one, "caja");
        }

        /// <summary>Malla plana de caras orientadas (para los volúmenes de la comprobación).</summary>
        class CheckMesh
        {
            readonly List<Vector3> vertices = new List<Vector3>(), normals = new List<Vector3>();
            readonly List<int> triangles = new List<int>();

            public void Tri(Vector3 a, Vector3 b, Vector3 c, Vector3 outward)
            {
                Vector3 n = Vector3.Cross(b - a, c - a);
                if (n.sqrMagnitude < 1e-12f) return;
                if (Vector3.Dot(n, outward) < 0f) { (b, c) = (c, b); n = -n; }
                int k = vertices.Count;
                vertices.Add(a); vertices.Add(b); vertices.Add(c);
                for (int i = 0; i < 3; i++) normals.Add(n.normalized);
                triangles.Add(k); triangles.Add(k + 1); triangles.Add(k + 2);
            }

            public void Quad(Vector3 a, Vector3 b, Vector3 c, Vector3 d, Vector3 outward)
            {
                Tri(a, b, c, outward);
                Tri(a, c, d, outward);
            }

            public Mesh ToMesh(string name)
            {
                var mesh = new Mesh { name = name };
                mesh.SetVertices(vertices);
                mesh.SetNormals(normals);
                mesh.SetTriangles(triangles, 0);
                mesh.RecalculateBounds();
                return mesh;
            }
        }
    }
}
