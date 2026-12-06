using System;
using System.Linq;
using System.Collections.Generic;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        const string TonoSala = "Sala de lectura - ";

        [MenuItem("El Bosque/Valdara/Ajustar el óculo y la cara de Lira")]
        public static void ApplyLuzBiblioteca()
        {
            var scene = SceneManager.GetActiveScene();
            if (scene.path != ValdaraPath || EditorApplication.isPlayingOrWillChangePlaymode)
                throw new InvalidOperationException("Abre Valdara en edición.");
            Transform room = scene.GetRootGameObjects().Single(go => go.name == "Mundo").transform
                .Find("Aldea/Biblioteca de Lira/Sala de lectura");
            AjustarCristalYLira(room);
            var world=scene.GetRootGameObjects().Single(go=>go.name=="Mundo").transform;
            var vecina=world.Find(GrupoClaridad+"/Lira en su casa");
            if (vecina)
            {
                AplicarPelajeDeSala(vecina);
                Transform puerta=room.parent.Find("Umbral de entrada");
                vecina.SetPositionAndRotation(LugarDeLiraEnElDescanso(puerta),Quaternion.Euler(0,puerta.eulerAngles.y+165f,0));
            }
            EditorSceneManager.MarkSceneDirty(scene);
        }

        static Vector3 LugarDeLiraEnElDescanso(Transform umbral) =>
            umbral.TransformPoint(new Vector3(-1.15f,.02f,-.88f));

        static void AjustarCristalYLira(Transform room)
        {
            // El foco de 66 y su máscara siguen dibujando los ocho radios en la tarima.
            // Solo cambia la cara del vidrio que mira al lector, independiente del haz, los faroles y la savia.
            foreach (string piece in new[]{"Óculo de ocho radios","Hojas detrás del cristal"})
            {
                var glass=room.Find(piece).GetComponent<MeshRenderer>();
                glass.sharedMaterials=glass.sharedMaterials.Select(source =>
                {
                    var key=NombreEnSala(source);
                    if (key=="Vidrio")
                        return MaterialDeSala(ReadingMaterials,key,new Color(.77f,.82f,.88f),new Color(1.03f,.78f,.43f));
                    if (key=="VidrieraDeHojas")
                        return MaterialDeSala(ReadingMaterials,key,new Color(.80f,.84f,.90f),new Color(.94f,.76f,.46f));
                    return source;
                }).ToArray();
            }
            AplicarPelajeDeSala(room.Find("Puesto de Lira/Lira"));
        }

        // La lámpara de entrada y el rebote cálido del interior inciden en estos dos ejemplares
        // de Lira. Los ojos, las manos, las antenas y la ropa conservan su pintura.
        static void AplicarPelajeDeSala(Transform lira)
        {
            if (!lira) return;
            var tonos=new Dictionary<string,Material>();
            foreach (var skin in lira.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                skin.sharedMaterials=skin.sharedMaterials.Select(source =>
                {
                    string key=NombreEnSala(source);
                    if (!(key is "Lira Pelaje" or "Lira PelajeCara" or "Lira PelajeClaro" or "Lira Mecha" or "Lira Mechon"))
                        return source;
                    if (!tonos.TryGetValue(key,out var local))
                    {
                        local=MaterialDeSala(NpcMaterialFolder,key,new Color(.73f,.79f,.85f),null);
                        tonos.Add(key,local);
                    }
                    return local;
                }).ToArray();
        }

        static string NombreEnSala(Material material)
        {
            if (!material) return "";
            return material.name.StartsWith(TonoSala,StringComparison.Ordinal) ? material.name.Substring(TonoSala.Length) : material.name;
        }

        static Material MaterialDeSala(string sourceFolder,string key,Color multiplier,Color? emission)
        {
            string path=ReadingMaterials+"/"+TonoSala+key+".mat";
            var source=AssetDatabase.LoadAssetAtPath<Material>(sourceFolder+"/"+key+".mat");
            if (!source) throw new InvalidOperationException("Falta el material original de la biblioteca: "+key);
            var local=AssetDatabase.LoadAssetAtPath<Material>(path);
            if (!local)
            {
                local=new Material(source){name=TonoSala+key};
                AssetDatabase.CreateAsset(local,path);
            }
            else
            {
                local.shader=source.shader;
                local.CopyPropertiesFromMaterial(source);
            }
            local.SetColor("_BaseColor",source.GetColor("_BaseColor")*multiplier);
            if (emission.HasValue) local.SetColor("_EmissionColor",emission.Value);
            EditorUtility.SetDirty(local);
            AssetDatabase.SaveAssetIfDirty(local);
            return local;
        }
    }
}
