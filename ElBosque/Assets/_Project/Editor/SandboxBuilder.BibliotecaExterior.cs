using System;
using System.Collections.Generic;
using ElBosque.Audio;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        const string LibraryExteriorModel = Root + "/Art/Models/AccesoBiblioteca_v3.fbx";
        const string LibraryCollisionModel = Root + "/Art/Models/AccesoBiblioteca.fbx";
        const string LibraryTrunkMesh = "Biblioteca_Arbol_Tronco";
        const string LibraryModelMaterials = Root + "/Materials/BibliotecaExterior";

        /// <summary>Rehace el acceso de C04 en la escena abierta. Conserva el claro, la copa y las referencias de los sistemas de luz.</summary>
        public static string ApplyBibliotecaValdara()
        {
            Scene scene = SceneManager.GetActiveScene();
            if (scene.path != ValdaraPath || EditorApplication.isPlayingOrWillChangePlaymode)
                return "Abre Valdara en edición.";
            if (scene.isDirty) return "Hay cambios sin guardar en Valdara.";
            var world = Array.Find(scene.GetRootGameObjects(), go => go.name == "Mundo");
            Transform library = world ? world.transform.Find("Aldea/Biblioteca de Lira") : null;
            if (!library) return "No se encontró el árbol de la biblioteca.";
            ValidateLibraryCarving();
            Transform threshold = MountLibraryEntrance(library);
            // Conserva las referencias a Lira, ambas llegadas, las cinco lecturas y el puesto.
            var room = library.Find("Sala de lectura");
            if (room) ApplyReadingCarving(room);
            else BuildLibraryInterior(library, threshold);
            EditorSceneManager.MarkSceneDirty(scene);
            return EditorSceneManager.SaveScene(scene) ? "Biblioteca de Lira preparada." : "Error al guardar Valdara.";
        }

        static Transform MountLibraryEntrance(Transform library)
        {
            GameObject model = AssetDatabase.LoadAssetAtPath<GameObject>(LibraryExteriorModel);
            if (!model || !model.transform.Find("Hoja_Izquierda") || !model.transform.Find("Descansillo"))
                throw new InvalidOperationException("Falta el modelo del acceso de Lira en " + LibraryExteriorModel);
            var collisionModel = AssetDatabase.LoadAssetAtPath<GameObject>(LibraryCollisionModel);
            if (!collisionModel) throw new InvalidOperationException("Falta la geometría del recorrido anterior.");
            foreach (var source in model.GetComponentsInChildren<MeshFilter>(true))
                if (source.name.StartsWith("Raiz_", StringComparison.Ordinal) && !collisionModel.transform.Find(source.name))
                    throw new InvalidOperationException("Falta la referencia de colisión de " + source.name);
            Transform trunk = library.Find("Tronco");
            Transform modelTrunk = trunk.Find(LibraryTrunkMesh);
            var previousRenderer = modelTrunk ? modelTrunk.GetComponent<MeshRenderer>() : null;
            // LuzRegional guarda el índice del vidrio junto al Renderer. La importación puede ordenar
            // los submeshes por uso. Conservamos el índice serializado al sustituir la geometría.
            int previousGlass = previousRenderer ? Array.FindIndex(previousRenderer.sharedMaterials,
                material => material && material.name == "Luz miel") : -1;
            for (int i = trunk.childCount - 1; i >= 0; --i)
            {
                Transform child = trunk.GetChild(i);
                if (child.name.EndsWith(" (bloqueo)", StringComparison.Ordinal))
                    Object.DestroyImmediate(child.gameObject);
            }
            Transform art = LibraryChild(trunk,"Acceso de lectura");
            // Conserva también los hijos de los faroles que la iluminación haya registrado.
            foreach (var original in collisionModel.GetComponentsInChildren<MeshFilter>(true))
            {
                if (model.transform.Find(original.name)) continue;
                var removed = art.Find(original.name);
                if (removed) Object.DestroyImmediate(removed.gameObject);
            }
            Transform threshold = library.Find("Umbral de entrada");
            if (!threshold) threshold = Group("Umbral de entrada", library);
            threshold.SetLocalPositionAndRotation(new Vector3(0f,.96f,-3.35f), Quaternion.identity);
            var materials = new Dictionary<Material, Material>();
            foreach (MeshFilter source in model.GetComponentsInChildren<MeshFilter>(true))
            {
                if (!source.sharedMesh) continue;
                string name = source.name;
                bool isTrunk = name == LibraryTrunkMesh;
                bool isDoor = name.StartsWith("Hoja_", StringComparison.Ordinal);
                Transform parent = isDoor ? threshold : isTrunk ? trunk : art;
                string label = isDoor ? (name == "Hoja_Izquierda" ? "Puerta izquierda" : "Puerta derecha") : name;
                Transform part = isTrunk ? modelTrunk : parent.Find(label);
                if (!part) part = Group(label, parent);
                // El FBX está montado con pivotes individuales. Como en Kit(), su malla ya está
                // en los ejes de Unity. La distancia al origen del modelo da la posición de encaje.
                Vector3 position = model.transform.InverseTransformPoint(source.transform.position);
                part.SetLocalPositionAndRotation(position - (isDoor ? threshold.localPosition : Vector3.zero), Quaternion.identity);
                var filter = part.GetComponent<MeshFilter>();
                if (!filter) filter = part.gameObject.AddComponent<MeshFilter>();
                var renderer = part.GetComponent<MeshRenderer>();
                if (!renderer) renderer = part.gameObject.AddComponent<MeshRenderer>();
                var slots = source.GetComponent<MeshRenderer>().sharedMaterials;
                var mapped = new Material[slots.Length];
                for (int i = 0; i < slots.Length; i++)
                {
                    if (!materials.TryGetValue(slots[i], out mapped[i]))
                    {
                        mapped[i] = LibraryExteriorMaterial(slots[i]);
                        materials.Add(slots[i], mapped[i]);
                    }
                }
                filter.sharedMesh = source.sharedMesh;
                renderer.sharedMaterials = mapped;
                if (isTrunk && previousGlass >= 0 && (previousGlass >= mapped.Length || mapped[previousGlass].name != "Luz miel"))
                    PreserveLibraryGlassSlot(filter, renderer, previousGlass);
                if (name.StartsWith("Raiz_", StringComparison.Ordinal))
                {
                    var oldRoot = collisionModel.transform.Find(name);
                    LibraryComponent<MeshCollider>(part).sharedMesh = oldRoot.GetComponent<MeshFilter>().sharedMesh;
                }
                if (name == "FaldaDelPuente")
                {
                    LibraryComponent<MeshCollider>(part).sharedMesh = filter.sharedMesh;
                    LibraryComponent<FootstepSurface>(part).Configure(Surface.Piedra);
                }
                if (name.StartsWith("Baranda_", StringComparison.Ordinal) || name == "Estanteria")
                {
                    Bounds bounds = filter.sharedMesh.bounds;
                    var collider = LibraryComponent<BoxCollider>(part);
                    collider.center = bounds.center;
                    collider.size = bounds.size;
                }
            }

            bool hasBarkWall = art.Find("Pared de corteza");
            for (int i = 0; !hasBarkWall && i < 18; i++)
            {
                float angle = (50f + i * 260f / 17f) * Mathf.Deg2Rad;
                var normal = new Vector3(Mathf.Sin(angle),0,-Mathf.Cos(angle));
                var wall = Blocker("Pared de corteza",art,normal*2.63f + Vector3.up*2.9f,new Vector3(.87f,6f,.60f));
                wall.transform.localRotation = Quaternion.LookRotation(normal);
            }
            if (!art.Find("Fondo del umbral")) Blocker("Fondo del umbral",art,new Vector3(0,2.1f,-2.03f),new Vector3(3.35f,4.8f,.43f));
            Transform porch = art.Find("Descansillo");
            var platform = LibraryComponent<BoxCollider>(porch);
            platform.center = new Vector3(0,.46f,1.066f);
            platform.size = new Vector3(4.50f,.99f,2.14f);
            LibraryComponent<FootstepSurface>(porch).Configure(Surface.Piedra);

            // Los escalones de 16 cm superan stepOffset. Una sola pendiente de 16° proporciona
            // apoyo continuo en ambos sentidos, también en el empalme con el terreno y el descanso.
            Transform stairs = LibraryChild(art,"Apoyo continuo de la escalera");
            Vector3 start = new Vector3(0,-.015f,-8.18f);
            Vector3 finish = new Vector3(0,.955f,-4.85f);
            Vector3 rise = finish - start;
            stairs.localRotation = Quaternion.LookRotation(rise,Vector3.up);
            stairs.localPosition = (start + finish)*.5f - stairs.localRotation*Vector3.up*.09f;
            var ramp = LibraryComponent<BoxCollider>(stairs);
            ramp.size = new Vector3(3.56f,.18f,rise.magnitude);
            LibraryComponent<FootstepSurface>(stairs).Configure(Surface.Piedra);
            MountLibraryPorchLights(art);
            FrameLibraryApproach(art);
            return threshold;
        }

        static void PreserveLibraryGlassSlot(MeshFilter filter, MeshRenderer renderer, int before)
        {
            // El Mesh se guarda como asset únicamente cuando el importador compactó sus slots.
            var slots = new List<Material>(renderer.sharedMaterials);
            int current = slots.FindIndex(m => m && m.name == "Luz miel");
            if (current < 0) throw new InvalidOperationException("El modelo de biblioteca carece de su vidrio de miel.");
            var source = filter.sharedMesh;
            const string path = LibraryModelMaterials + "/Tronco con vidrio.asset";
            var copy = AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if (!copy)
            {
                copy = Object.Instantiate(source);
                AssetDatabase.CreateAsset(copy, path);
            }
            else EditorUtility.CopySerialized(source, copy);
            var oldIndices = new List<int[]>();
            for (int i = 0; i < source.subMeshCount; ++i) oldIndices.Add(source.GetTriangles(i));
            while (slots.Count <= before) { slots.Add(slots[0]); oldIndices.Add(Array.Empty<int>()); }
            (slots[before], slots[current]) = (slots[current], slots[before]);
            (oldIndices[before], oldIndices[current]) = (oldIndices[current], oldIndices[before]);
            copy.subMeshCount = slots.Count;
            for (int i=0; i<slots.Count; i++) copy.SetTriangles(oldIndices[i], i, false);
            filter.sharedMesh = copy;
            renderer.sharedMaterials = slots.ToArray();
            EditorUtility.SetDirty(copy);
            AssetDatabase.SaveAssetIfDirty(copy);
        }

        static Material LibraryExteriorMaterial(Material source)
        {
            if (source.name == "LuzMiel")
            {
                var existing = AssetDatabase.LoadAssetAtPath<Material>(MaterialFolder + "/Luz miel.mat");
                return existing ? existing : KitMat(source);
            }
            if (!AssetDatabase.IsValidFolder(LibraryModelMaterials)) AssetDatabase.CreateFolder(Root + "/Materials", "BibliotecaExterior");
            string path = LibraryModelMaterials + "/" + source.name + ".mat";
            var mat = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (!mat)
            {
                mat = new Material(Shader.Find("ElBosque/Dibujo"));
                AssetDatabase.CreateAsset(mat,path);
            }
            if (source.name == "CortezaEscamadaLira")
            {
                string barkPath = Root + "/Art/Textures/BibliotecaExterior/CortezaEscamadaLira.png";
                var paint = AssetDatabase.LoadAssetAtPath<Texture2D>(barkPath);
                if (!paint) throw new InvalidOperationException("Falta la pintura de corteza " + barkPath);
                mat.shader = Shader.Find("Universal Render Pipeline/Lit");
                mat.SetTexture("_BaseMap",paint);
                mat.SetColor("_BaseColor",Color.white);
                mat.SetFloat("_Smoothness",.15f);
                EditorUtility.SetDirty(mat);
                AssetDatabase.SaveAssetIfDirty(mat);
                return mat;
            }
            Color tint = source.color;
            // Teselas de pincel trazadas para la biblioteca. La media sRGB de los tres
            // mapas es aprox. 0,78; se neutraliza para conservar el color de la madera o losa.
            string texture;
            float scale;
            switch (source.name)
            {
                case "Corteza": case "Siena": case "Surco": case "LomoCorteza":
                    texture = "Estrias de siena"; scale = .54f; break;
                case "Nogal": case "Viga": case "Roble": case "MielMadera":
                    texture = "Veta de roble"; scale = .90f; break;
                case "Arenisca": case "LosaMalva": case "LosaCrema": case "Junta":
                    texture = "Grano de arenisca"; scale = .68f; break;
                case "LechoLiquen": case "HiedraVerdal": case "HiedraNueva": case "OroDeHoja":
                    texture = "Pinceladas de liquen"; scale = .82f; break;
                default:
                    texture = null; scale = 1f; break;
            }
            if (texture != null)
            {
                var map = AssetDatabase.LoadAssetAtPath<Texture2D>(Root + "/Art/Textures/BibliotecaExterior/" + texture + ".png");
                if (!map) throw new InvalidOperationException("Falta la textura exterior " + texture);
                tint = new Color(tint.r/.78f,tint.g/.78f,tint.b/.78f);
                mat.SetTexture("_BaseMap",map);
            }
            mat.SetColor("_BaseColor",tint);
            mat.SetFloat("_MapScale",scale);
            mat.SetFloat("_MapObjectSpace",1f);
            if (source.name == "VidrioLiraBorde")
                mat.SetColor("_EmissionColor",new Color(.25f,.088f,.012f));
            else if (source.name == "VidrioLiraAmbar")
                mat.SetColor("_EmissionColor",new Color(.95f,.47f,.08f));
            else if (source.name == "VidrioLiraClaro")
                mat.SetColor("_EmissionColor",new Color(1.85f,1.48f,.68f));
            EditorUtility.SetDirty(mat);
            AssetDatabase.SaveAssetIfDirty(mat);
            return mat;
        }
    }
}
