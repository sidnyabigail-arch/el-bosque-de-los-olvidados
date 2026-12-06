using System;
using System.Collections.Generic;
using System.Linq;
using ElBosque.Interaction;
using ElBosque.Mission;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        const string GuestArt = Root + "/Art/CabanaHuesped";
        const string GuestRoomName = "Ajuar de la cabaña de huéspedes";
        static readonly Dictionary<string, string> CabinPigments = new Dictionary<string, string>
        {
            {"Nogal","614436"}, {"Avellana","9b6845"}, {"Miel","bd875c"}, {"Taracea","dbad6e"}, {"Loza","66887b"},
            {"Lacre","a6534a"}, {"Hierro","554e52"}, {"Lino","e4cdb0"}, {"Costura","bcaa91"}, {"Trigo","c2a26a"},
            {"Salvia","72856d"}, {"Tinta","414858"}, {"Arcilla","c28162"}, {"Vidrio","7197a1"}, {"Nube","bcd2bf"},
            {"Bosque","58766c"}, {"Lana","fffbf3"}, {"Hebra","aa805c"}
        };

        public static string ApplyGuestCabin()
        {
            var scene = SceneManager.GetActiveScene();
            if (EditorApplication.isPlaying || scene.path != ValdaraPath) return "Abre la escena de Valdara fuera de Play.";
            var sleeper = UnityEngine.Object.FindAnyObjectByType<BedPerformance>();
            if (!sleeper) throw new InvalidOperationException("Instala primero el corto de la primera noche.");
            InstallCabinFurniture(GameObject.Find("Mundo/Cabaña de Brumo").transform, sleeper);
            EditorSceneManager.MarkSceneDirty(scene);
            return "Cama, ventana y muestras de paño montadas.";
        }

        // El constructor completo también pasa por aquí cuando termina de montar el corto del dormitorio.
        static void InstallCabinFurniture(Transform cabin, BedPerformance sleeper)
        {
            var kit = AssetDatabase.LoadAssetAtPath<GameObject>(GuestArt + "/AjuarHuesped.fbx");
            var eyelids = AssetDatabase.LoadAssetAtPath<Texture2D>(GuestArt + "/GatoDormido.png");
            if (!kit || !eyelids) throw new InvalidOperationException("Faltan el ajuar de Brumo o el atlas del gato dormido.");
            var materials = new Dictionary<string, Material>();
            Remove(cabin, GuestRoomName);
            Transform room = Group(GuestRoomName, cabin);
            Transform Piece(string name, Transform parent, Vector3 offset)
            {
                Transform original = kit.transform.Find(name);
                if (!original) throw new InvalidOperationException($"Falta {name} en el kit de la cabaña.");
                Transform item = Group(name, parent);
                item.localPosition = offset;
                Renderer source = original.GetComponent<Renderer>();
                Renderer renderer;
                if (name == "Manta")
                {
                    var mesh = source is SkinnedMeshRenderer skin ? skin.sharedMesh : original.GetComponent<MeshFilter>().sharedMesh;
                    if (mesh.blendShapeCount == 0) throw new InvalidOperationException("La manta necesita su forma Arropar.");
                    var fabric = item.gameObject.AddComponent<SkinnedMeshRenderer>();
                    fabric.sharedMesh = mesh;
                    fabric.updateWhenOffscreen = true;
                    fabric.localBounds = new Bounds(new Vector3(0, .42f, .07f), new Vector3(1.05f, .94f, 1.45f));
                    renderer = fabric;
                }
                else
                {
                    item.gameObject.AddComponent<MeshFilter>().sharedMesh = original.GetComponent<MeshFilter>().sharedMesh;
                    renderer = item.gameObject.AddComponent<MeshRenderer>();
                }
                renderer.sharedMaterials = source.sharedMaterials.Select(sourceMaterial => {
                    string pigment = sourceMaterial.name;
                    if (!materials.TryGetValue(pigment, out var m)) materials[pigment] = m = CabinMaterial(pigment);
                    return m;
                }).ToArray();
                return item;
            }

            var bed = cabin.Find("Cama");
            var pillowMark = new SerializedObject(sleeper).FindProperty("mattress").objectReferenceValue as Transform;
            if (pillowMark) pillowMark.position = bed.TransformPoint(new Vector3(-.03f, .44f, .36f));
            bed.Find("Colchón").GetComponent<Renderer>().enabled = false;
            bed.Find("Almohada").GetComponent<Renderer>().enabled = false;
            Piece("Lecho", room, bed.localPosition);
            var blanket = Piece("Manta", room, bed.localPosition).GetComponent<SkinnedMeshRenderer>();
            Piece("Ajuar", room, Vector3.zero);
            var window = Group("Ventana del huésped", room);
            window.SetLocalPositionAndRotation(new Vector3(2.045f, 1.05f, -.55f), Quaternion.Euler(0, 90, 0));
            Piece("Marco", window, Vector3.zero);
            Transform left = Piece("Postigo", window, new Vector3(-.355f, 0, -.078f));
            Transform right = Piece("Postigo", window, new Vector3(.355f, 0, -.078f));
            right.localScale = new Vector3(-1, 1, 1);
            left.localRotation = Quaternion.Euler(0, 142, 0);
            right.localRotation = Quaternion.Euler(0, -142, 0);
            var shutters = window.gameObject.AddComponent<GuestShutters>();
            var latch = Group("Cierre y manilla", window);
            latch.localPosition = new Vector3(0, -.21f, -.215f);
            SetRef(shutters, "point", latch);
            SetString(shutters, "persistentId", "valdara.cabana.cierre_ventana");
            SetRef(shutters, "left", left);
            SetRef(shutters, "right", right);

            Transform samples = Piece("Muestras", room, new Vector3(-.26f, .86f, 1.54f));
            var choice = samples.gameObject.AddComponent<BedspreadChoice>();
            SetString(choice, "persistentId", "valdara.cabana.pano");
            SetRef(choice, "blanket", blanket);
            SetRef(sleeper, "blanket", blanket);
            SetRef(sleeper, "closedEyes", eyelids);
        }

        static Material CabinMaterial(string key)
        {
            if (!CabinPigments.TryGetValue(key, out string pigment)) throw new InvalidOperationException("Pigmento de la cabaña desconocido: " + key);
            string path = $"{GuestArt}/{key}.mat";
            var mat = AssetDatabase.LoadAssetAtPath<Material>(path);
            bool fabric = key == "Lana";
            if (!mat)
            {
                mat = new Material(Shader.Find(fabric ? "ElBosque/DibujoPersonaje" : "ElBosque/Dibujo"));
                AssetDatabase.CreateAsset(mat, path);
            }
            ColorUtility.TryParseHtmlString("#" + pigment, out var color);
            mat.SetColor("_BaseColor", color);
            if (fabric)
            {
                mat.SetTexture("_BaseMap", AssetDatabase.LoadAssetAtPath<Texture2D>(GuestArt + "/Paño de telar.png"));
                mat.SetFloat("_TexelsPerMeter", 620);
                mat.SetFloat("_Cull", 0);
            }
            if (key == "Avellana" || key == "Nogal" || key == "Miel")
            {
                mat.SetTexture("_BaseMap", AssetDatabase.LoadAssetAtPath<Texture2D>(GuestArt + "/Veta de avellano.png"));
                mat.SetFloat("_MapScale", 1.4f);
                mat.SetFloat("_MapObjectSpace", 1);
            }
            EditorUtility.SetDirty(mat);
            return mat;
        }
    }
}
