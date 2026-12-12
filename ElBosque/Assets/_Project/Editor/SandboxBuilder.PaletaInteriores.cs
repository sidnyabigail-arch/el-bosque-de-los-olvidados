using System;
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        const string MaterialesInteriores = "Assets/_Project/Materials/InterioresCampana";
        const string ModelosInteriores = "Assets/_Project/Art/Models/Resources/Interiores/";
        static readonly string[] KitsInteriores =
        {
            "Relojeria_v1", "CasaNaraInvierno_v1", "TechoNara_v1", "GaleriaPacto_v1", "CasaComunal_v1", "LasDosCasas_v1"
        };

        // RGB lineal de las fuentes de Blender. Las claves compartidas por dos kits tienen una sola definición.
        static readonly Dictionary<string, Color> TintesInteriores = new Dictionary<string, Color>(StringComparer.Ordinal)
        {
            { "Cobre", new Color(0.6f, 0.251f, 0.125f) },
            { "ComunalAliso", new Color(0.52f, 0.28f, 0.13f) },
            { "ComunalArena", new Color(0.45f, 0.36f, 0.27f) },
            { "ComunalAvena", new Color(0.82f, 0.69f, 0.47f) },
            { "ComunalCal", new Color(0.66f, 0.54f, 0.39f) },
            { "ComunalCobre", new Color(0.67f, 0.37f, 0.14f) },
            { "ComunalHierro", new Color(0.095f, 0.105f, 0.107f) },
            { "ComunalIndigo", new Color(0.095f, 0.21f, 0.24f) },
            { "ComunalNogal", new Color(0.2f, 0.116f, 0.08f) },
            { "ComunalPizarra", new Color(0.29f, 0.3f, 0.28f) },
            { "ComunalRoble", new Color(0.32f, 0.145f, 0.07f) },
            { "ComunalSalvia", new Color(0.27f, 0.37f, 0.22f) },
            { "ComunalTeja", new Color(0.49f, 0.15f, 0.085f) },
            { "ComunalVidrioMiel", new Color(1.0f, 0.63f, 0.2f) },
            { "ComunalViga", new Color(0.16f, 0.082f, 0.059f) },
            { "CristalCielo", new Color(0.58f, 0.79f, 0.83f) },
            { "CristalMarino", new Color(0.22f, 0.57f, 0.68f) },
            { "CuerdaAldea", new Color(0.58f, 0.45f, 0.28f) },
            { "EsmalteAzul", new Color(0.035f, 0.23f, 0.265f) },
            { "HiedraAldea", new Color(0.22f, 0.34f, 0.11f) },
            { "HiedraAldeaClara", new Color(0.42f, 0.5f, 0.16f) },
            { "HierroAldea", new Color(0.12f, 0.11f, 0.12f) },
            { "LatonAldea", new Color(0.62f, 0.44f, 0.16f) },
            { "LonaCrema", new Color(0.74f, 0.6f, 0.47f) },
            { "LonaRoja", new Color(0.52f, 0.22f, 0.21f) },
            { "LuzFarolAldea", new Color(1.0f, 0.86f, 0.52f) },
            { "MaderaAldea", new Color(0.4f, 0.26f, 0.18f) },
            { "MaderaAldeaClara", new Color(0.58f, 0.4f, 0.26f) },
            { "MaderaAldeaOscura", new Color(0.21f, 0.13f, 0.1f) },
            { "NaraAbedul", new Color(0.42f, 0.23f, 0.12f) },
            { "NaraAvena", new Color(0.76f, 0.63f, 0.42f) },
            { "NaraBronce", new Color(0.6f, 0.35f, 0.14f) },
            { "NaraChampan", new Color(0.97f, 0.71f, 0.36f) },
            { "NaraCielo", new Color(0.35f, 0.54f, 0.63f) },
            { "NaraCiruela", new Color(0.245f, 0.108f, 0.162f) },
            { "NaraGreda", new Color(0.55f, 0.226f, 0.119f) },
            { "NaraGrosella", new Color(0.43f, 0.1f, 0.106f) },
            { "NaraHierro", new Color(0.082f, 0.09f, 0.102f) },
            { "NaraHorizonte", new Color(0.475f, 0.55f, 0.64f) },
            { "NaraIndigo", new Color(0.105f, 0.17f, 0.285f) },
            { "NaraJarabe", new Color(0.32f, 0.096f, 0.063f) },
            { "NaraNieve", new Color(0.67f, 0.785f, 0.815f) },
            { "NaraNogal", new Color(0.14f, 0.067f, 0.045f) },
            { "NaraPapel", new Color(0.88f, 0.76f, 0.55f) },
            { "NaraPetroleo", new Color(0.055f, 0.198f, 0.208f) },
            { "NaraPino", new Color(0.088f, 0.204f, 0.15f) },
            { "NaraSalvia", new Color(0.275f, 0.41f, 0.232f) },
            { "OroPulido", new Color(0.92f, 0.61f, 0.24f) },
            { "PactoAbeto", new Color(0.127f, 0.066f, 0.043f) },
            { "PactoBasalto", new Color(0.095f, 0.123f, 0.163f) },
            { "PactoBronce", new Color(0.445f, 0.244f, 0.091f) },
            { "PactoCaliza", new Color(0.39f, 0.418f, 0.415f) },
            { "PactoEsmalte", new Color(0.045f, 0.185f, 0.19f) },
            { "PactoHielo", new Color(0.373f, 0.508f, 0.584f) },
            { "PactoLejania", new Color(0.217f, 0.32f, 0.397f) },
            { "PactoNieve", new Color(0.77f, 0.853f, 0.87f) },
            { "PactoOro", new Color(0.72f, 0.466f, 0.194f) },
            { "PactoPizarra", new Color(0.192f, 0.243f, 0.291f) },
            { "PactoSombra", new Color(0.116f, 0.2f, 0.26f) },
            { "PactoVela", new Color(1.0f, 0.64f, 0.236f) },
            { "PapelMiel", new Color(0.86f, 0.61f, 0.31f) },
            { "Salvia", new Color(0.16f, 0.35f, 0.19f) },
            { "Tejido", new Color(0.19f, 0.08f, 0.095f) },
            { "Tinta", new Color(0.024f, 0.025f, 0.045f) },
            { "VentanaOscura", new Color(0.06f, 0.09f, 0.1f) },
            { "YesoLaguna", new Color(0.206f, 0.34f, 0.345f) },
        };

        [MenuItem("El Bosque/Arte/Aplicar paleta de interiores de campaña")]
        public static void AplicarPaletaInteriores()
        {
            var shader = AssetDatabase.LoadAssetAtPath<Shader>("Assets/_Project/Shaders/Dibujo.shader");
            if (!shader) throw new InvalidOperationException("Falta el shader Dibujo.");
            var fibra = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/_Project/Art/Textures/Cumbres/Fibra de alerce.png");
            if (!fibra) throw new InvalidOperationException("Falta la fibra de alerce.");
            var planes = KitsInteriores.Select(nombre =>
            {
                string ruta = ModelosInteriores + nombre + ".fbx";
                var importador = AssetImporter.GetAtPath(ruta) as ModelImporter;
                var modelo = AssetDatabase.LoadAssetAtPath<GameObject>(ruta);
                if (!importador || !modelo) throw new InvalidOperationException("Falta importar " + ruta);
                var usados = modelo.GetComponentsInChildren<Renderer>(true).SelectMany(r => r.sharedMaterials).Distinct().ToArray();
                if (usados.Length == 0 || usados.Any(m => !m))
                    throw new InvalidOperationException("Hay mallas sin materiales en " + ruta);
                var internos = AssetDatabase.LoadAllAssetsAtPath(ruta).OfType<Material>().ToArray();
                var mapa = importador.GetExternalObjectMap();
                var ids = new HashSet<AssetImporter.SourceAssetIdentifier>();
                foreach (var usado in usados)
                {
                    var externos = mapa.Where(par => par.Key.type == typeof(Material) && par.Value == usado).ToArray();
                    if (externos.Length > 0)
                        foreach (var par in externos) ids.Add(par.Key);
                    else if (internos.Contains(usado))
                    {
                        ids.Add(new AssetImporter.SourceAssetIdentifier(typeof(Material), usado.name));
                    }
                    else throw new InvalidOperationException(ruta + " contiene un material externo sin clave de origen: " + usado.name);
                }
                foreach (var id in ids)
                    if (!TintesInteriores.ContainsKey(id.name))
                        throw new InvalidOperationException("Falta RGB lineal de " + id.name + " en " + ruta);
                return (ruta, ids);
            }).ToArray();

            if (!AssetDatabase.IsValidFolder(MaterialesInteriores))
                AssetDatabase.CreateFolder("Assets/_Project/Materials", "InterioresCampana");
            var permanentes = new Dictionary<string, Material>(StringComparer.Ordinal);
            foreach (string clave in planes.SelectMany(p => p.ids).Select(id => id.name).Distinct().OrderBy(n => n))
            {
                string ruta = MaterialesInteriores + "/" + clave + ".mat";
                var material = AssetDatabase.LoadAssetAtPath<Material>(ruta);
                bool nuevo = !material;
                if (nuevo) material = new Material(shader) { name = clave };
                else material.shader = shader;
                PintarInterior(material, clave, fibra);
                if (nuevo) AssetDatabase.CreateAsset(material, ruta);
                else EditorUtility.SetDirty(material);
                permanentes.Add(clave, material);
            }
            foreach (var material in permanentes.Values) AssetDatabase.SaveAssetIfDirty(material);
            foreach (var plan in planes)
            {
                var importador = (ModelImporter)AssetImporter.GetAtPath(plan.ruta);
                var mapa = importador.GetExternalObjectMap();
                bool cambiado = false;
                foreach (var id in plan.ids)
                {
                    if (mapa.TryGetValue(id, out var previo) && previo == permanentes[id.name]) continue;
                    importador.AddRemap(id, permanentes[id.name]);
                    cambiado = true;
                }
                if (cambiado) importador.SaveAndReimport();
                var modelo = AssetDatabase.LoadAssetAtPath<GameObject>(plan.ruta);
                var materiales = modelo.GetComponentsInChildren<Renderer>(true).SelectMany(r => r.sharedMaterials);
                if (materiales.Any(m => !m || !permanentes.TryGetValue(m.name, out var esperado) || esperado != m))
                    throw new InvalidOperationException("Remap incompleto en " + plan.ruta);
            }
            Debug.Log($"Paleta de campaña: {planes.Length} FBX, {permanentes.Count} materiales permanentes.");
        }

        static void PintarInterior(Material m, string clave, Texture2D fibra)
        {
            var rgb = TintesInteriores[clave];
            m.SetColor("_BaseColor", rgb.gamma);
            bool madera = clave == "ComunalRoble" || clave == "ComunalViga" || clave == "ComunalAliso"
                || clave == "ComunalNogal" || clave == "NaraNogal" || clave == "NaraAbedul" || clave == "PactoAbeto"
                || clave.StartsWith("MaderaAldea", StringComparison.Ordinal) || clave == "EntramadoAldea";
            bool metal = clave.Contains("Bronce") || clave.Contains("Cobre") || clave.Contains("Hierro")
                || clave.Contains("Laton") || clave.Contains("Oro");
            m.SetTexture("_BaseMap", madera ? fibra : null);
            m.SetFloat("_MapScale", .68f);
            m.SetFloat("_MapObjectSpace", 1f);
            m.SetColor("_ShadeColor", new Color(.69f,.63f,.68f));
            m.SetFloat("_LightWrap", .56f);
            m.SetFloat("_ShadeSoftness", .10f);
            m.SetFloat("_ShadeThreshold", .02f);
            m.SetFloat("_HighlightBoost", metal ? .23f : .035f);
            float emision = clave switch
            {
                "PactoVela" => .45f,
                "LuzFarolAldea" => .36f,
                "ComunalVidrioMiel" => .30f,
                "VentanaLuz" => .20f,
                "CristalMarino" or "CristalCielo" => .14f,
                _ => 0f
            };
            Color luz = rgb * emision;
            luz.a = 1f;
            m.SetColor("_EmissionColor", luz.gamma);
        }
    }
}
