using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using static ElBosque.Ambient.VidaAmbiental;

namespace ElBosque.Ambient
{
    /// <summary>Recorridos y poses de los modelos de Blender. El reloj, la pausa, la calidad y el
    /// movimiento reducido los gobierna la VidaAmbiental de esta misma escena.</summary>
    public sealed partial class FaunaDeAguaYAire : MonoBehaviour
    {
        const string Carpeta = "FaunaDeAguaYAire/";
        sealed class Animal
        {
            public Transform cuerpo;
            public SkinnedMeshRenderer piel;
            public int[] claves;
            public Vector3 centro, largo, corto;
            public float fase, velocidad, escala, nivel, periodoSalto, primerSalto;
            public float carril, temperamento;
            public int circuitoHalcon;
            public MeshRenderer espuma, salida;
            public MaterialPropertyBlock agua;
        }

        readonly List<Animal> animales = new List<Animal>();
        bool halcones;
        Mesh anillos;
        public int Individuos => animales.Count;

        public static FaunaDeAguaYAire Crear(Transform vida, Habitat[] habitats)
        {
            bool aves = vida.gameObject.scene.name == "CumbresEco";
            if (!aves && vida.gameObject.scene.name != "AldeaSumergida") return null;
            GameObject modelo = Resources.Load<GameObject>(Carpeta + (aves ? "HalconEco" : "KoiLago"));
            if (!modelo || !modelo.GetComponentInChildren<SkinnedMeshRenderer>(true)) return null;
            string[] nombres = aves ? new[] {"Peregrino"} : LibreasKoi;
            var pinturas = new Material[nombres.Length];
            for (int i = 0; i < nombres.Length; i++)
            {
                pinturas[i] = Resources.Load<Material>(Carpeta + nombres[i]);
                if (!pinturas[i]) return null;
            }
            var hijo = new GameObject(aves ? "Halcones de las Cumbres" : "Koi del lago");
            hijo.transform.SetParent(vida, false);
            var conjunto = hijo.AddComponent<FaunaDeAguaYAire>();
            conjunto.halcones = aves;
            if (aves) conjunto.CrearHalcones(habitats, modelo, pinturas[0]);
            else conjunto.CrearKoi(habitats, modelo, pinturas);
            return conjunto;
        }

        Animal Modelo(GameObject modelo, Material pintura, string nombre)
        {
            // El contenedor separado conserva los ejes y la escala de importación del FBX.
            var marco = new GameObject(nombre);
            marco.transform.SetParent(transform,false);
            GameObject copia = Instantiate(modelo,marco.transform,false);
            var piel = copia.GetComponentInChildren<SkinnedMeshRenderer>(true);
            piel.sharedMaterial=pintura; piel.updateWhenOffscreen=false;
            piel.shadowCastingMode=ShadowCastingMode.Off;
            string[] nombres = halcones ? ClavesHalcon : ClavesKoi;
            var claves = new int[nombres.Length];
            for (int k = 0; k < nombres.Length; k++)
            {
                claves[k] = -1;
                for (int indice = 0; indice < piel.sharedMesh.blendShapeCount; indice++)
                    if (piel.sharedMesh.GetBlendShapeName(indice).EndsWith(nombres[k], StringComparison.Ordinal))
                    {
                        claves[k] = indice;
                        break;
                    }
            }
            var animal = new Animal { cuerpo=marco.transform,piel=piel,claves=claves };
            animales.Add(animal);return animal;
        }

        public void Actualizar(float reloj, bool visible, float densidad, bool reducido)
        {
            for (int i=0;i<animales.Count;i++)
            {
                Animal a=animales[i];
                bool mostrar=visible && a.nivel<densidad;
                if (a.piel.enabled!=mostrar) a.piel.enabled=mostrar;
                if (!mostrar)
                {
                    if (a.espuma && a.espuma.enabled) a.espuma.enabled=false;
                    if (a.salida && a.salida.enabled) a.salida.enabled=false;
                    continue;
                }
                if (halcones) Volar(a,reloj,reducido);
                else Nadar(a,reloj,reducido);
            }
        }

        static readonly string[] ClavesHalcon = { "Batida", "Remonte", "Planeo", "Timon", "MunecaAlta", "MunecaBaja" };

        static void Poses(Animal a, int i, float fuerza)
        {
            int clave = a.claves[i];
            if (clave >= 0) a.piel.SetBlendShapeWeight(clave, 100f * Mathf.Clamp01(fuerza));
        }


        void OnDestroy() { if(anillos) Destroy(anillos); }
    }
}
