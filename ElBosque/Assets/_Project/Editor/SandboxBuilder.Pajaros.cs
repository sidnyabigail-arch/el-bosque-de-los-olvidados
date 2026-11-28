using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using System.Text;
using ElBosque.Mission;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Pájaros posados que huyen del gato (<see cref="FleeOnApproach"/>) en Valdara, 2026-11-27. Antes eran 15 sueltos, uno
    /// cada ~11 m encima del camino del sendero: al andarlo salían uno tras otro y cada uno sonaba. Ahora son bandadas de
    /// dos o tres con huecos grandes entre ellas, en sitios donde un pájaro se posa (una peña, unas raíces, el banco de la
    /// plaza) y en la hierba o la tierra de al lado (junto a un muro, entre bancales, junto a unas cajas), a distintas distancias del camino: dos
    /// bandadas del sendero salen al pasar y las demás solo si el gato se acerca. Cada bandada sale entera y suena una vez.
    /// Los sitios se eligieron con los datos de la escena (lo pisable, las matas que los taparían y las piezas de debajo:
    /// tools/pendiente/pajaros/prueba/sitios.py). <see cref="ApplyValdaraBirds"/> los rehace en la escena abierta.
    /// </summary>
    public static partial class SandboxBuilder
    {
        /// <summary>Una bandada: nombre, pieza del kit de los posados y sus pájaros (x, z y sobre qué pieza se posa; null = suelo).</summary>
        struct BirdFlock
        {
            public string Name, Kit;
            public (float x, float z, string perch)[] Birds;
            public BirdFlock(string name, string kit, params (float, float, string)[] birds) { Name = name; Kit = kit; Birds = birds; }
        }

        // Del arco de la entrada al puente A. El camino pasa a 2–3 m de la orilla (salen al pasar); los demás, en claros y junto
        // al muro. Sobre el muro, un bancal o las cajas no se posan: su malla no da una superficie limpia (quedaban dentro).
        static readonly BirdFlock[] SenderoBirdFlocks =
        {
            new BirdFlock("Bandada del claro de la entrada", "Pajaro_Posado_A", (15.2f, -124.4f, "Roca_Media_B"), (13.25f, -123f, null), (13.75f, -124.5f, null)),
            new BirdFlock("Bandada de la orilla del sendero", "Pajaro_Posado_B", (22.5f, -108.5f, null), (22f, -107.75f, null)),
            new BirdFlock("Bandada de las raíces", "Pajaro_Posado_A", (13.3f, -89.5f, "Raiz_A"), (12.25f, -90f, null)),
            new BirdFlock("Bandada del muro", "Pajaro_Posado_B", (2.05f, -67.9f, null), (1.8f, -67.4f, null)),
            new BirdFlock("Bandada del claro del puente", "Pajaro_Posado_A", (8.4f, -36.6f, "Roca_Media_A"), (6.7f, -36.6f, null)),
        };

        // La aldea: el banco del este de la plaza (lejos del cruce de Pip), entre los bancales del huerto de Brumo y junto a las
        // cajas del frutal.
        static readonly BirdFlock[] VillageBirdFlocks =
        {
            new BirdFlock("Bandada del banco de la plaza", "Pajaro_Posado_B", (3.9f, -7.3f, "Banco"), (3f, -8.6f, null)),
            new BirdFlock("Bandada del huerto de Brumo", "Pajaro_Posado_A", (-29.6f, -6.7f, null), (-31f, -6.7f, null)),
            new BirdFlock("Bandada del frutal", "Pajaro_Posado_B", (1.2f, 31.5f, null), (1.75f, 32f, null)),
        };

        static readonly string[] BirdPieces = { "Pajaro_Posado_A", "Pajaro_Posado_B", "Pajaro_Vuelo" };

        /// <summary>Los del sendero, en su grupo «Vida» (lo llama <see cref="BuildSenderoLife"/>).</summary>
        static string BuildSenderoBirds(Transform life) => BuildBirdFlocks(life, "Pájaros", SenderoBirdFlocks, 77);

        /// <summary>Los de la aldea, en «Mundo» (lo llama <see cref="BuildValdara"/>, con la aldea ya puesta: se posan en sus piezas).</summary>
        static string BuildVillageBirds(Transform world) => BuildBirdFlocks(world, "Pájaros de la aldea", VillageBirdFlocks, 78);

        static string BuildBirdFlocks(Transform parent, string groupName, BirdFlock[] flocks, int seed)
        {
            if (channels.Count == 0) DefineChannels();
            Physics.SyncTransforms();
            Transform holder = Group(groupName, parent);
            var random = new System.Random(seed);
            var report = new StringBuilder();
            foreach (BirdFlock flock in flocks)
            {
                Transform group = Group(flock.Name, holder);
                var members = new List<FleeOnApproach>();
                foreach ((float x, float z, string perch) in flock.Birds)
                {
                    var spot = new Vector3(x, 0f, z);
                    float y = BirdPerch(spot, perch, out string on);
                    Transform bird = Group("Pájaro", group);
                    bird.SetPositionAndRotation(new Vector3(x, y, z), Quaternion.Euler(0f, (float)random.NextDouble() * 360f, 0f));
                    GameObject resting = NKit(flock.Kit, bird, Vector3.zero, 0f, 1.7f);
                    GameObject flying = NKit("Pajaro_Vuelo", bird, Vector3.zero, 0f, 1.7f);
                    var flee = bird.gameObject.AddComponent<FleeOnApproach>();
                    SetRef(flee, "resting", resting);
                    SetRef(flee, "flying", flying);
                    members.Add(flee);
                    report.Append($"{flock.Name}: ({x:0.00}, {y:0.00}, {z:0.00}) sobre {on}; {BirdCheck(bird.position)}\n");
                }
                foreach (FleeOnApproach member in members)
                    Set(member, "flock", p =>
                    {
                        p.arraySize = members.Count;
                        for (int i = 0; i < members.Count; i++) p.GetArrayElementAtIndex(i).objectReferenceValue = members[i];
                    });
            }
            string summary = $"{groupName}: {flocks.Length} bandadas, {flocks.Sum(f => f.Birds.Length)} pájaros\n{report}";
            Debug.Log("[El Bosque] " + summary);
            return summary;
        }

        static MethodInfo intersectRayMesh;

        /// <summary>
        /// Altura a la que se posa: sobre la pieza <paramref name="perch"/> (la más alta con ese nombre que tenga debajo, por
        /// su malla), o en el suelo. Dice dónde quedó.
        /// </summary>
        static float BirdPerch(Vector3 spot, string perch, out string on)
        {
            float ground = GroundHeight(spot);
            on = "el suelo";
            if (string.IsNullOrEmpty(perch)) return ground;
            intersectRayMesh ??= typeof(HandleUtility).GetMethod("IntersectRayMesh", BindingFlags.Static | BindingFlags.NonPublic);
            float best = float.MinValue;
            Vector3 normal = Vector3.up;
            foreach (MeshRenderer renderer in Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Exclude))
            {
                if (renderer.name != perch) continue;
                Bounds b = renderer.bounds;
                if (spot.x < b.min.x || spot.x > b.max.x || spot.z < b.min.z || spot.z > b.max.z) continue;
                var filter = renderer.GetComponent<MeshFilter>();
                if (filter == null || filter.sharedMesh == null || intersectRayMesh == null) continue;
                var ray = new Ray(new Vector3(spot.x, b.max.y + 1f, spot.z), Vector3.down);
                object[] args = { ray, filter.sharedMesh, renderer.transform.localToWorldMatrix, null };
                if (!(bool)intersectRayMesh.Invoke(null, args)) continue;
                var hit = (RaycastHit)args[3];
                if (hit.point.y > best) { best = hit.point.y; normal = hit.normal; }
            }
            if (best == float.MinValue)
            {
                Debug.LogWarning($"[El Bosque] Pájaros: no encuentro «{perch}» bajo ({spot.x:0.0}, {spot.z:0.0}); va al suelo");
                on = $"el suelo (SIN «{perch}»)";
                return ground;
            }
            on = $"{perch} a {best - ground:0.00} m" + (normal.y < 0.7f ? $" (INCLINADO {Mathf.Acos(Mathf.Clamp01(normal.y)) * Mathf.Rad2Deg:0}°)" : "");
            return best;
        }

        /// <summary>
        /// Comprobación de un pájaro ya puesto: qué colisiones tocan su cuerpo (nada, si está bien posado) y a cuánto puede
        /// llegar el gato (cápsula de 0,2 m libre sobre el suelo, buscando en anillos cada 0,25 m hasta 3 m).
        /// </summary>
        static string BirdCheck(Vector3 at)
        {
            Collider[] touching = Physics.OverlapSphere(at + Vector3.up * 0.13f, 0.08f, ~0, QueryTriggerInteraction.Ignore);
            string body = touching.Length == 0 ? "cuerpo libre" : "TOCA " + string.Join(", ", touching.Select(c => c.name).Distinct());
            for (float r = 0.25f; r <= 3.01f; r += 0.25f)
                for (int k = 0; k < 24; k++)
                {
                    float a = k * Mathf.PI * 2f / 24f;
                    var p = new Vector3(at.x + Mathf.Cos(a) * r, 0f, at.z + Mathf.Sin(a) * r);
                    if (!Physics.Raycast(new Vector3(p.x, at.y + 3f, p.z), Vector3.down, out RaycastHit floor, 8f, ~0, QueryTriggerInteraction.Ignore)) continue;
                    if (floor.normal.y < 0.7f || Mathf.Abs(floor.point.y - GroundHeight(p)) > 0.4f) continue;
                    Vector3 f = floor.point;
                    if (!Physics.CheckCapsule(f + Vector3.up * 0.45f, f + Vector3.up * 0.75f, 0.2f, ~0, QueryTriggerInteraction.Ignore))
                        return $"{body}; el gato llega a {r:0.00} m";
                }
            return body + "; el gato NO llega a menos de 3 m";
        }

        /// <summary>
        /// Rehace solo los pájaros (los del sendero en «Mundo/Sendero/Vida» y los de la aldea) en la escena de Valdara abierta y
        /// la guarda. Quita también los 15 sueltos de antes. Usa los materiales de las piezas tal como están (no reescribe
        /// ninguno) y no toca nada más: reconstruir Valdara entera reescribe materiales de otras regiones.
        /// </summary>
        public static string ApplyValdaraBirds()
        {
            var scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
            if (scene.path != ValdaraPath) return "La escena abierta no es Valdara: " + scene.path;
            GameObject root = GameObject.Find("Mundo");
            Transform life = root != null ? root.transform.Find("Sendero/Vida") : null;
            if (life == null) return "Falta «Mundo/Sendero/Vida»";
            int removed = 0;
            foreach (Transform child in life.Cast<Transform>().ToArray())
                if ((child.name == "Pájaro" && child.GetComponent<FleeOnApproach>() != null) || child.name == "Pájaros")
                {
                    removed += child.GetComponentsInChildren<FleeOnApproach>(true).Length;
                    Object.DestroyImmediate(child.gameObject);
                }
            Transform village = root.transform.Find("Pájaros de la aldea");
            if (village != null)
            {
                removed += village.GetComponentsInChildren<FleeOnApproach>(true).Length;
                Object.DestroyImmediate(village.gameObject);
            }

            LoadSenderoPieces();
            UseExistingSenderoMaterials(BirdPieces);
            string report = BuildSenderoBirds(life) + BuildVillageBirds(root.transform);
            if (senderoMissing.Count > 0) report += "Piezas que faltan en los FBX: " + string.Join(", ", senderoMissing) + "\n";
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            return $"Quitados {removed} pájaros; puestos {root.GetComponentsInChildren<FleeOnApproach>(true).Length}\n" + report;
        }

        /// <summary>
        /// Pone en la caché de materiales del sendero los que ya existen para estas piezas, sin reescribirlos: así colocar
        /// pájaros no cambia ningún material (NMat los rehace con sus valores al construir la región entera).
        /// </summary>
        static void UseExistingSenderoMaterials(params string[] pieces)
        {
            foreach (string piece in pieces)
            {
                if (!senderoPieces.TryGetValue(piece, out var found)) continue;
                foreach (Material source in found.materials)
                {
                    string key = source != null ? source.name : "SenderoRoca";
                    if (SenderoReused.TryGetValue(key, out string mapped)) key = mapped;
                    if (senderoMaterialCache.ContainsKey(key) || !SenderoMaterials.TryGetValue(key, out JardinMaterial spec)) continue;
                    var existing = AssetDatabase.LoadAssetAtPath<Material>($"{SenderoMaterialFolder}/{spec.Name}.mat");
                    if (existing != null) senderoMaterialCache[key] = existing;
                }
            }
        }
    }
}
