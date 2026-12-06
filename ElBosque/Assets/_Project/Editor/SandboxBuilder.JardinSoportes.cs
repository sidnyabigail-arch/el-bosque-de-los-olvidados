using System;
using System.Linq;
using ElBosque.Mission;
using UnityEditor;
using UnityEngine;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        static void PrepareGardenSupports(Transform world)
        {
            const string file = Root + "/Art/Models/ExpedicionJardin/SignosYRaices.fbx";
            var meshes = AssetDatabase.LoadAllAssetsAtPath(file).OfType<Mesh>().ToDictionary(mesh => mesh.name);
            var animated = meshes["RaicesApartables"];
            if (animated.blendShapeCount != 1)
                throw new InvalidOperationException("Las raíces del Jardín requieren su forma apartada de Blender.");
            var terrace = world.Find("Terraza de la Guardiana");
            var stelae = terrace.Cast<Transform>().Where(t => t.name == "Estela (sujeción)").ToArray();
            if (stelae.Length != 3) throw new InvalidOperationException("Faltan estelas en la terraza de la Guardiana.");
            var bronze = JMat("Oro");
            foreach (var t in stelae)
            {
                var symbol = t.localPosition.x < 0 ? GardenRootSupport.Sign.Corola :
                    t.localPosition.x > 4 ? GardenRootSupport.Sign.Gotas : GardenRootSupport.Sign.Atardecer;
                var markerName = "Relieve bajo las raíces";
                Remove(t, markerName);
                var group = Group(markerName, t);
                var roots = t.Find("Estela_Raices").GetComponent<MeshRenderer>();
                var skin = group.gameObject.AddComponent<SkinnedMeshRenderer>();
                skin.sharedMesh = animated;
                skin.sharedMaterials = roots.sharedMaterials;
                skin.localBounds = animated.bounds;
                roots.enabled = false;
                var carving = Group("Relieve de " + symbol, group);
                carving.localPosition = new Vector3(0, .82f, -.14f);
                carving.gameObject.AddComponent<MeshFilter>().sharedMesh = meshes[symbol.ToString()];
                carving.gameObject.AddComponent<MeshRenderer>().sharedMaterial = bronze;
                carving.gameObject.SetActive(false);
                var point = Group("Borde de las raíces", group);
                point.localPosition = new Vector3(0, .60f, -.66f);
                var station = group.gameObject.AddComponent<GardenRootSupport>();
                SetString(station, "persistentId", GardenRootSupport.Station(symbol));
                SetInt(station, "priority", 4);
                Set(station, "symbol", v => v.enumValueIndex = (int)symbol);
                SetRef(station, "strands", skin);
                SetRef(station, "carving", carving.gameObject);
                SetRef(station, "point", point);
            }

            var fountain = world.Find("Fuente/La luz que repite");
            var pattern = fountain.Find("Corolas del brocal").GetComponent<SkinnedMeshRenderer>();
            const string path = "Flores hacia la terraza";
            Remove(fountain, path);
            var walk = Group(path, fountain);
            // Dos apoyos de la aguja sobre el suelo transitable; las conchas visibles marcan el mismo rodeo.
            Group("Recodo de las conchas", walk).localPosition = new Vector3(-3.82f, 0, 2.15f);
            Group("Paso oeste del brocal", walk).localPosition = new Vector3(-3.72f, 0, -.93f);
            var places = new[] { new Vector3(3.88f,.025f,-2.98f), new Vector3(4.65f,.025f,.82f),
                                 new Vector3(3.05f,.025f,4.55f), new Vector3(.69f,.025f,6.66f) };
            var flowers = new SkinnedMeshRenderer[places.Length];
            for (int i = 0; i < places.Length; i++)
            {
                var copy = UnityEngine.Object.Instantiate(pattern.gameObject, walk, false);
                copy.name = "Corolas del camino " + (i + 1);
                copy.transform.localPosition = places[i];
                copy.transform.localRotation = Quaternion.Euler(0, 31f + 43f * i, 0);
                flowers[i] = copy.GetComponent<SkinnedMeshRenderer>();
            }
            SetRefs(fountain.GetComponentInChildren<GardenFountainLoop>(), "terraceFlowers", flowers);
        }
    }
}
