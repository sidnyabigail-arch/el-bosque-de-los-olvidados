#if BOSQUE_PRUEBAS_PLAZA
using System.Collections;
using System.Collections.Generic;
using ElBosque.Cameras;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.Player;
using ElBosque.UI;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace ElBosque.DevTools
{
    [DefaultExecutionOrder(110)] // Después de CameraDirector.LateUpdate.
    public sealed class PlazaTestAccess : MonoBehaviour
    {
        readonly List<Transform> inscriptions = new List<Transform>(6);
        readonly List<bool> showingReverse = new List<bool>(6);
        static readonly Quaternion Reverse = Quaternion.Euler(0f, 180f, 0f);
        readonly RaycastHit[] floors = new RaycastHit[32];
        Camera view;
        GameObject returnMarker;
        Material signMaterial;
        MaterialPropertyBlock signTint;

        void OnDestroy()
        {
            if (signMaterial) Destroy(signMaterial);
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Register()
        {
            SceneManager.sceneLoaded -= Install;
            SceneManager.sceneLoaded += Install;
        }

        static void Install(Scene scene, LoadSceneMode mode)
        {
            if (scene.name == "Inicio" || (scene.name != "Valdara" && !PlazaTestRoutes.AwayFromPlaza)) return;
            var host = new GameObject("Puestos de viaje de pruebas");
            SceneManager.MoveGameObjectToScene(host, scene);
            host.AddComponent<PlazaTestAccess>();
        }

        IEnumerator Start()
        {
            yield return null; // SaveSystem.Start ya ha restaurado los pies del gato.
            var cat = FindAnyObjectByType<CatMotor>();
            if (!cat) yield break;
            var shader = Shader.Find("ElBosque/Dibujo");
            if (!shader || !shader.isSupported)
            {
                Debug.LogError("No se pudo cargar el shader ElBosque/Dibujo para los puestos de viaje.");
                yield break;
            }
            signMaterial = new Material(shader) { name = "Puestos de viaje de pruebas" };
            signTint = new MaterialPropertyBlock();
            view = Camera.main;
            var spawn = cat.transform.position;
            var director = FindAnyObjectByType<CameraDirector>();
            while (director && !director.IsCameraSafe) yield return null;
            if (PlazaTestRoutes.AwayFromPlaza)
            {
                Place(cat, spawn, -1);
                PlazaTestRoutes.ShowArrivalHint();
            }
            else
                for (int i = 0; i < PlazaTestRoutes.Count; i++)
                    Place(cat, new Vector3(-6 + 2.4f * i, .02f, -7.2f), i);
        }

        void Place(CatMotor cat, Vector3 anchor, int index)
        {
            bool returning = index < 0;
            int attempts = returning ? 240 : 25;
            for (int attempt = 0; attempt < attempts; attempt++)
            {
                Vector3 offset;
                bool narrow = returning && attempt >= 96;
                if (returning)
                {
                    // En una pasarela, probar a la misma altura y a espaldas del gato
                    // conserva el foco que ya tiene enfrente al llegar.
                    int local = narrow ? attempt - 96 : attempt;
                    float radius = narrow ? 1.4f + (local / 24) * .39f : 1.65f + local * .055f;
                    float angle = narrow ? (local % 24) * 15f : local * 137.5f;
                    offset = Quaternion.Euler(0,angle,0) * -cat.transform.forward * radius;
                }
                else
                {
                    float angle = attempt * 137.5f * Mathf.Deg2Rad;
                    offset = new Vector3(Mathf.Cos(angle),0,Mathf.Sin(angle)) * (attempt * .07f);
                }
                if (!TryFloor(cat,anchor+offset, anchor.y, .8f,out var feet) ||
                    !cat.IsSpaceFree(feet + Vector3.up * .04f)) continue;
                if (returning && !ReturnApproachIsFree(cat,anchor,feet,narrow)) continue;
                var station = new GameObject(index < 0 ? "Regreso a la plaza" : PlazaTestRoutes.Title(index));
                station.transform.SetParent(transform, false);
                station.transform.position = feet;
                station.AddComponent<PlazaTestStation>().Configure(index);
                var post = station.transform;
                if (returning)
                {
                    returnMarker = new GameObject("Mojón de regreso");
                    post = returnMarker.transform;
                    post.SetParent(station.transform, false);
                    post.localScale = Vector3.one * .48f;
                }
                Piece(post, "Pie", new Vector3(0,.08f,0), new Vector3(.42f,.16f,.38f), new Color(.28f,.18f,.11f));
                Piece(post, "Poste", new Vector3(0,.42f,0), new Vector3(.16f,.72f,.16f), new Color(.38f,.24f,.15f));
                var face = new GameObject("Tablero").transform;
                face.SetParent(post, false);
                face.localPosition = Vector3.up * 1.11f;
                if (view) face.rotation = Quaternion.Euler(0f, view.transform.eulerAngles.y, 0f);
                Piece(face, "Señal", Vector3.zero, new Vector3(2.08f,1.02f,.08f), new Color(.045f,.16f,.17f));
                string title = returning ? "PLAZA" : PlazaTestRoutes.Title(index);
                if (title == "Jardín del Último Atardecer") title = "Jardín del\nÚltimo Atardecer";
                var inscription = new GameObject("Inscripción").transform;
                inscription.SetParent(face, false);
                Lettering(inscription, "TP DE PRUEBAS", .33f, .26f, new Color(1f,.86f,.55f));
                Lettering(inscription, title, -.15f, .57f, Color.white);
                inscriptions.Add(inscription);
                showingReverse.Add(false);
                return;
            }
            Debug.LogError("No hay suelo accesible para el puesto de pruebas " + index + " en " + anchor);
        }

        bool TryFloor(CatMotor cat, Vector3 sample, float previousHeight, float maxStep, out Vector3 feet)
        {
            feet = default;
            sample.y = previousHeight + 1.25f;
            int count = Physics.RaycastNonAlloc(sample,Vector3.down,floors,2.6f,~0,QueryTriggerInteraction.Ignore);
            float lowestDifference = float.PositiveInfinity;
            for (int i=0;i<count;i++)
            {
                var hit = floors[i];
                if (hit.normal.y < .78f || hit.transform.IsChildOf(cat.transform)) continue;
                float difference = Mathf.Abs(hit.point.y - previousHeight);
                if (difference > maxStep || difference >= lowestDifference) continue;
                feet = hit.point;
                lowestDifference = difference;
            }
            return !float.IsPositiveInfinity(lowestDifference);
        }

        bool ReturnApproachIsFree(CatMotor cat, Vector3 spawn, Vector3 feet, bool narrow)
        {
            float separation = narrow ? 1.25f : 2.7f;
            var direction = Vector3.ProjectOnPlane(feet - spawn, Vector3.up);
            foreach (var other in InteractableRegistry.All)
            {
                var point = other.InteractionPoint;
                if (Mathf.Abs(point.y - feet.y) > 1.5f) continue;
                var offset = Vector3.ProjectOnPlane(point - feet, Vector3.up);
                if (offset.sqrMagnitude < separation * separation) return false;
                // No conducir al jugador a través de un arco al caminar al cartel.
                if (narrow && !(other is RegionPassage) && !(other is GardenPassage)) continue;
                var fromSpawn = Vector3.ProjectOnPlane(point - spawn, Vector3.up);
                float along = Vector3.Dot(fromSpawn, direction) / direction.sqrMagnitude;
                if (along > 0f && along < 1f && (fromSpawn - along * direction).sqrMagnitude < 1.2f * 1.2f)
                    return false;
            }
            int steps = Mathf.CeilToInt(direction.magnitude / .4f);
            float previousHeight = spawn.y;
            for (int i = 1; i <= steps; i++)
            {
                var sample = Vector3.Lerp(spawn, feet, (float)i / steps);
                if (!TryFloor(cat,sample,previousHeight,.32f,out var ground) ||
                    !cat.IsSpaceFree(ground + Vector3.up * .04f)) return false;
                previousHeight = ground.y;
            }
            return true;
        }

        void LateUpdate()
        {
            if (returnMarker)
            {
                bool visible = !Cutscene.AnyPlaying;
                if (returnMarker.activeSelf != visible) returnMarker.SetActive(visible);
            }
            if (inscriptions.Count == 0) return;
            if (!view || !view.isActiveAndEnabled) view = Camera.main;
            if (!view) return;
            bool parallel = view.orthographic;
            var cameraTransform = view.transform;
            var cameraPosition = cameraTransform.position;
            var towardsCamera = -cameraTransform.forward;
            for (int i = 0; i < inscriptions.Count; i++)
            {
                var inscription = inscriptions[i];
                var board = inscription.parent;
                // La cara impresa ocupa Z local negativo. En ISO los rayos son paralelos.
                bool reverse = Vector3.Dot(board.forward, parallel ? towardsCamera : cameraPosition - board.position) > 0f;
                if (reverse == showingReverse[i]) continue;
                showingReverse[i] = reverse;
                inscription.localRotation = reverse ? Reverse : Quaternion.identity;
            }
        }

        static void Lettering(Transform face, string caption, float y, float height, Color color)
        {
            var letters = new GameObject(caption);
            letters.transform.SetParent(face, false);
            letters.transform.localPosition = new Vector3(0,y,-.046f);
            var text = letters.AddComponent<TextMesh>();
            var assets = PauseMenuAssets.Load();
            if (assets && assets.textFont)
            {
                text.font = assets.textFont;
                letters.GetComponent<MeshRenderer>().sharedMaterial = text.font.material;
            }
            text.text = caption;
            text.anchor = TextAnchor.MiddleCenter;
            text.alignment = TextAlignment.Center;
            text.fontSize = 64;
            text.characterSize = .1f;
            text.lineSpacing = .85f;
            text.color = color;
            var extent = letters.GetComponent<MeshRenderer>().localBounds.size;
            if (extent.x > 0 && extent.y > 0)
                letters.transform.localScale = Vector3.one * Mathf.Min(1.97f / extent.x, height / extent.y);
        }

        Transform Piece(Transform parent, string name, Vector3 at, Vector3 size, Color color)
        {
            var piece = GameObject.CreatePrimitive(PrimitiveType.Cube);
            piece.name = name;
            var collider = piece.GetComponent<Collider>();
            collider.enabled = false;
            Destroy(collider);
            piece.transform.SetParent(parent, false);
            piece.transform.localPosition = at;
            piece.transform.localScale = size;
            var renderer = piece.GetComponent<Renderer>();
            renderer.sharedMaterial = signMaterial;
            signTint.SetColor("_BaseColor", color);
            renderer.SetPropertyBlock(signTint);
            return piece.transform;
        }
    }
}
#endif
