using System;
using ElBosque.Combat;
using UnityEditor;
using UnityEngine;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        public static SoporteConservador CrearSoporteConservador(Transform parent, Vector3 posicionMundo, Vector3 centroArena, string nombre)
        {
            var puesto = new GameObject(nombre);
            puesto.transform.SetParent(parent, false);
            puesto.transform.position = posicionMundo;
            Vector3 haciaCentro = Vector3.ProjectOnPlane(centroArena - posicionMundo, Vector3.up);
            if (haciaCentro.sqrMagnitude > 0.0001f)
                puesto.transform.rotation = Quaternion.LookRotation(haciaCentro);

            Transform baseSoporte = puesto.transform;
            var roto = PiezaDeSoporte("Soporte_Cristal_Roto", baseSoporte, Vector3.zero, 0f);
            var entero = PiezaDeSoporte("Soporte_Cristal", baseSoporte, Vector3.zero, 0f);
            var glifo = PiezaDeSoporte("Zona_Segura_Glifo", baseSoporte, new Vector3(0f, 0.025f, 0f), 0f);
            glifo.transform.localScale = Vector3.one * 1.5f;
            var raiz = PiezaDeSoporte("Conducto_Boca", baseSoporte, new Vector3(0f, 0f, 0.05f), 90f);
            var tramo = PiezaDeSoporte("Conducto_Tramo_A", baseSoporte, new Vector3(0f, 0f, 0.90f), 90f);
            // La caja sigue el haz grueso. Las raicillas laterales no bloquean los pies.
            var impacto = tramo.AddComponent<BoxCollider>();
            impacto.center = new Vector3(0f, 0.25f, 0f);
            impacto.size = new Vector3(1.55f, 0.50f, 0.65f);
            var soporte = puesto.AddComponent<SoporteConservador>();
            soporte.Configurar(impacto, roto, entero, glifo, raiz);
            return soporte;
        }

        // Emplea las mallas y los materiales ya importados. Montar el laboratorio no recalibra el arte del Corazón.
        static GameObject PiezaDeSoporte(string pieza, Transform padre, Vector3 local, float giro)
        {
            if (corazonPieces == null) LoadCorazonPieces();
            if (!corazonPieces.TryGetValue(pieza, out var kit))
                throw new InvalidOperationException($"Falta la pieza «{pieza}» del kit del Corazón.");
            var materiales = new Material[kit.materials.Length];
            for (int i = 0; i < materiales.Length; i++)
            {
                string clave = CorazonMaterialKey(kit.materials[i]);
                string ruta = $"{CorazonMaterialFolder}/{CorazonMaterials[clave].Name}.mat";
                materiales[i] = AssetDatabase.LoadAssetAtPath<Material>(ruta);
                if (!materiales[i]) throw new InvalidOperationException($"Falta el material de «{pieza}» en {ruta}.");
            }
            var go = new GameObject(pieza);
            go.transform.SetParent(padre, false);
            go.transform.SetLocalPositionAndRotation(local, Quaternion.Euler(0f, giro, 0f));
            go.AddComponent<MeshFilter>().sharedMesh = kit.mesh;
            go.AddComponent<MeshRenderer>().sharedMaterials = materiales;
            return go;
        }
    }
}
